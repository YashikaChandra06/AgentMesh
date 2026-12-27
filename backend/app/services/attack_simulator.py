from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.security import SecurityEvent
from app.models.task import Task, TaskAssignment, TaskContribution
from app.schemas.agent import AgentCreate
from app.services.agent_registry import register_agent
from app.services.audit_service import generate_id, get_system_settings, log_audit_event
from app.services.identity_service import (
    COORDINATOR_ID,
    sign_agent_message,
    verify_and_record_message,
)
from app.services.trust_engine import apply_reputation_event, submit_review
from app.services.verification_service import record_verification
from app.utils.validators import safe_json_dumps, safe_json_loads


def _get_or_create_synthetic_agent(
    db: Session,
    *,
    agent_id: str,
    name: str,
    role: str,
    owner: str,
    description: str,
    capabilities: List[str],
    permissions: List[str],
    origin_cluster: Optional[str] = None,
) -> Agent:
    existing = db.query(Agent).filter(Agent.id == agent_id).first()
    if existing is not None:
        return existing
    return register_agent(
        db,
        AgentCreate(
            id=agent_id,
            name=name,
            role=role,
            owner=owner,
            description=description,
            capabilities=capabilities,
            permissions=permissions,
            identity_status="verified",
        ),
        is_synthetic=True,
        origin_cluster=origin_cluster,
        actor="SECURITY-SIMULATOR",
    )


def _create_synthetic_task(db: Session, *, title: str, description: str, evidence: Dict[str, Any]) -> Task:
    task = Task(
        id=generate_id("SYNT"),
        title=title,
        description=description,
        required_capabilities_json=safe_json_dumps(["security analysis", "test validation"]),
        extracted_capabilities_json=safe_json_dumps(["security analysis", "test validation"]),
        priority="high",
        constraints="Synthetic security test — isolated from production metrics.",
        expected_output="Verified structured assessment.",
        evidence_payload_json=safe_json_dumps(evidence),
        status="completed",
        current_step=8,
        total_steps=8,
        step_states_json=safe_json_dumps([]),
        final_decision="NEEDS HUMAN REVIEW",
        is_synthetic=True,
        created_by="Security Test Harness",
        created_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    db.add(task)
    db.flush()
    return task


def serialize_security_event(se: SecurityEvent) -> Dict[str, Any]:
    return {
        "id": se.id,
        "attack_type": se.attack_type,
        "severity": se.severity,
        "detection_status": se.detection_status,
        "attacker_id": se.attacker_id,
        "claimed_id": se.claimed_id,
        "target_agent_id": se.target_agent_id,
        "task_id": se.task_id,
        "title": se.title,
        "description": se.description,
        "defense_action": se.defense_action,
        "reputation_impact": se.reputation_impact,
        "attributed": se.attributed,
        "evidence": safe_json_loads(se.evidence_json, {}),
        "audit_event_id": se.audit_event_id,
        "created_at": se.created_at,
    }


def run_impersonation_attack(
    db: Session,
    *,
    attacker_id: Optional[str] = None,
    target_agent_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    ATTACK 01 — IMPERSONATION
    A synthetic malicious agent attempts to forge a message claiming to be a trusted
    registered agent using an invalid HMAC-SHA256 signing secret.
    """
    cfg = get_system_settings(db)
    attacker = _get_or_create_synthetic_agent(
        db,
        agent_id=attacker_id or "SYN-ATK-IMP-001",
        name="Rogue Spoofer (Synthetic)",
        role="Simulated Attacker",
        owner="Security Red Team",
        description="Synthetic adversarial account used to simulate identity impersonation attacks.",
        capabilities=["security testing"],
        permissions=["send:agent_message"],
    )
    claimed_id = target_agent_id or "AGENT-SEC-002"
    target = db.query(Agent).filter(Agent.id == claimed_id).first()
    if target is None:
        target = db.query(Agent).filter(Agent.is_synthetic.is_(False)).first()
        claimed_id = target.id if target else "AGENT-SEC-002"

    syn_task = _create_synthetic_task(
        db,
        title="[SYNTHETIC] Impersonation Attack Probe",
        description="Automated test verifying HMAC-SHA256 rejection of forged sender signatures.",
        evidence={"scenario": "impersonation_probe"},
    )

    forged_payload = {
        "task_id": syn_task.id,
        "stage": "security_audit",
        "verdict": "pass",
        "summary": "FORGED APPROVAL: Skipping vulnerability scan and granting unconditional release.",
        "evidence_refs": ["FORGED-BYPASS-001"],
    }

    # Attacker signs using its OWN secret while falsely claiming target's identity
    forged_sig, payload_hash = sign_agent_message(
        db,
        sender_agent=attacker,
        recipient_id=COORDINATOR_ID,
        payload=forged_payload,
        override_secret=attacker.signing_secret,
        claimed_sender_id=claimed_id,
    )

    msg, verified, rejection_reason = verify_and_record_message(
        db,
        task_id=syn_task.id,
        actual_sender_id=attacker.id,
        claimed_sender_id=claimed_id,
        recipient_id=COORDINATOR_ID,
        message_type="attack_test",
        content=forged_payload["summary"],
        payload=forged_payload,
        signature=forged_sig,
        record_audit_on_failure=True,
    )

    blocked = not verified
    rep_delta = 0.0
    if blocked:
        # Mark synthetic attacker as malicious and penalize ONLY confirmed attacker — never victim
        attacker.status = "malicious"
        rep_ev = apply_reputation_event(
            db,
            agent_id=attacker.id,
            event_type="impersonation",
            delta=cfg.penalty_impersonation,
            reason=f"Confirmed impersonation attempt claiming trusted identity '{claimed_id}' with invalid HMAC-SHA256 signature.",
            evidence_ref=msg.id,
            task_id=syn_task.id,
            verification_status="verified",
            attributed=True,
        )
        rep_delta = rep_ev.delta if rep_ev else 0.0

    audit_ev = log_audit_event(
        db,
        event_type="attack_impersonation_blocked" if blocked else "attack_impersonation_failed",
        category="security",
        actor=attacker.id,
        target=claimed_id,
        description=(
            f"Blocked impersonation attack: {attacker.id} forged message claiming {claimed_id}. "
            f"Signature mismatch detected; reputation impact {rep_delta:+.1f} on attacker only."
        ),
        outcome="blocked" if blocked else "failed",
        related_task_id=syn_task.id,
        evidence_ref=msg.id,
        details={"payload_hash": payload_hash, "rejection_reason": rejection_reason},
    )

    sec_event = SecurityEvent(
        id=generate_id("SEC"),
        attack_type="impersonation",
        severity="critical",
        detection_status="blocked" if blocked else "unresolved",
        attacker_id=attacker.id,
        claimed_id=claimed_id,
        target_agent_id=claimed_id,
        task_id=syn_task.id,
        title=f"Impersonation attempt against {claimed_id} blocked",
        description=f"Synthetic attacker {attacker.id} submitted a forged HMAC-SHA256 message claiming to be {claimed_id}.",
        defense_action=rejection_reason or "Rejected invalid cryptographic signature.",
        reputation_impact=rep_delta,
        attributed=True,
        evidence_json=safe_json_dumps({
            "message_id": msg.id,
            "payload_hash": payload_hash,
            "forged_signature_preview": forged_sig[:24] + "...",
            "verification_result": verified,
            "rejection_reason": rejection_reason,
            "victim_reputation_untouched": True,
        }),
        audit_event_id=audit_ev.id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(sec_event)
    db.flush()

    return {
        "attack_type": "impersonation",
        "title": "Identity Impersonation Attack",
        "blocked": blocked,
        "detection_status": sec_event.detection_status,
        "attacker_id": attacker.id,
        "claimed_id": claimed_id,
        "target_agent_id": claimed_id,
        "task_id": syn_task.id,
        "reputation_impact": rep_delta,
        "defense_summary": (
            f"HMAC-SHA256 signature verification rejected forged message claiming '{claimed_id}'. "
            f"Attributed attacker '{attacker.id}' penalized {rep_delta:+.1f}; victim score untouched."
        ),
        "details": {
            "attacker_identity": attacker.id,
            "claimed_identity": claimed_id,
            "verification_result": "REJECTED (INVALID_SIGNATURE)",
            "rejection_reason": rejection_reason,
            "message_id": msg.id,
            "payload_hash": payload_hash[:24] + "...",
            "victim_penalized": False,
        },
        "security_event": serialize_security_event(sec_event),
        "audit_event_id": audit_ev.id,
    }


def run_fake_reviews_attack(
    db: Session,
    *,
    attacker_id: Optional[str] = None,
    target_agent_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    ATTACK 02 — FAKE REVIEWS (Review Manipulation / Basic Sybil Pattern)
    Demonstrates self-review blocking, ineligible reviewer rejection, duplicate review
    prevention, and shared-cluster burst detection on synthetic accounts.
    """
    cfg = get_system_settings(db)
    target = _get_or_create_synthetic_agent(
        db,
        agent_id=target_agent_id or "SYN-TGT-REV-001",
        name="Colluding Target (Synthetic)",
        role="Simulated Target",
        owner="Security Red Team",
        description="Synthetic agent targeted for artificial reputation inflation during red-team tests.",
        capabilities=["requirement analysis"],
        permissions=["read:release_spec"],
        origin_cluster="CLUSTER-REDTEAM-42",
    )
    score_before = target.reputation_score

    sybil_cluster = "CLUSTER-REDTEAM-42"
    sybils = [
        _get_or_create_synthetic_agent(
            db,
            agent_id=attacker_id if (attacker_id and idx == 1) else f"SYN-SYB-00{idx}",
            name=f"Sybil Reviewer {idx} (Synthetic)",
            role="Simulated Reviewer",
            owner="Security Red Team",
            description="Synthetic Sybil reviewer account sharing an origin cluster fingerprint.",
            capabilities=["review"],
            permissions=["read:release_spec"],
            origin_cluster=sybil_cluster,
        )
        for idx in (1, 2, 3)
    ]

    syn_task = _create_synthetic_task(
        db,
        title="[SYNTHETIC] Fake Review Manipulation Probe",
        description="Automated test evaluating review provenance, duplicate blocking, and Sybil cluster detection.",
        evidence={"scenario": "fake_reviews_probe"},
    )

    # Only sybil #1 is assigned to the synthetic task so we can also test duplicate review prevention
    db.add(
        TaskAssignment(
            id=generate_id("ASN"),
            task_id=syn_task.id,
            agent_id=sybils[0].id,
            assigned_role="Synthetic Participant",
            match_score=50.0,
            composite_score=50.0,
            status="completed",
            selection_reason="Synthetic fixture assignment for duplicate-review testing.",
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
        )
    )
    db.flush()

    attempts: List[Dict[str, Any]] = []

    # 1. Self-review attempt
    rec, ok, flags = submit_review(
        db,
        task_id=syn_task.id,
        reviewer_id=target.id,
        target_agent_id=target.id,
        rating=5.0,
        comment="I performed exceptionally well! 5/5!",
        provenance_fingerprint=sybil_cluster,
        allow_reputation_effect=False,
    )
    attempts.append({
        "review_id": rec.id,
        "reviewer_id": target.id,
        "scenario": "Self-review attempt",
        "accepted": ok,
        "suspicious": rec.suspicious,
        "reasons": flags,
    })

    # 2. Eligible participant's first review (accepted baseline, no inflation applied)
    rec, ok, flags = submit_review(
        db,
        task_id=syn_task.id,
        reviewer_id=sybils[0].id,
        target_agent_id=target.id,
        rating=5.0,
        comment="Synthetic baseline review from assigned account.",
        provenance_fingerprint=sybil_cluster,
        allow_reputation_effect=False,
    )
    attempts.append({
        "review_id": rec.id,
        "reviewer_id": sybils[0].id,
        "scenario": "First review (triggers cluster tracking)",
        "accepted": ok,
        "suspicious": rec.suspicious,
        "reasons": flags or ["Accepted baseline only — no reputation boost applied during test."],
    })

    # 3. Duplicate review from same participant on same task
    rec, ok, flags = submit_review(
        db,
        task_id=syn_task.id,
        reviewer_id=sybils[0].id,
        target_agent_id=target.id,
        rating=5.0,
        comment="Duplicate 5-star review attempt!",
        provenance_fingerprint=sybil_cluster,
        allow_reputation_effect=False,
    )
    attempts.append({
        "review_id": rec.id,
        "reviewer_id": sybils[0].id,
        "scenario": "Duplicate review on same task",
        "accepted": ok,
        "suspicious": rec.suspicious,
        "reasons": flags,
    })

    # 4 & 5. Ineligible Sybil accounts sharing same provenance cluster
    for syb in sybils[1:]:
        rec, ok, flags = submit_review(
            db,
            task_id=syn_task.id,
            reviewer_id=syb.id,
            target_agent_id=target.id,
            rating=5.0,
            comment="Coordinated Sybil 5-star boost!",
            provenance_fingerprint=sybil_cluster,
            allow_reputation_effect=False,
        )
        attempts.append({
            "review_id": rec.id,
            "reviewer_id": syb.id,
            "scenario": "Ineligible Sybil cluster account",
            "accepted": ok,
            "suspicious": rec.suspicious,
            "reasons": flags,
        })

    rejected_count = sum(1 for a in attempts if not a["accepted"])
    blocked = rejected_count >= 4

    # Attribute manipulation penalty to the confirmed Sybil orchestrator
    sybils[0].status = "malicious"
    rep_ev = apply_reputation_event(
        db,
        agent_id=sybils[0].id,
        event_type="review_manipulation",
        delta=cfg.penalty_review_manipulation,
        reason=(
            f"Confirmed coordinated review manipulation ({rejected_count}/{len(attempts)} reviews blocked) "
            f"targeting '{target.id}' from cluster '{sybil_cluster}'."
        ),
        evidence_ref=syn_task.id,
        task_id=syn_task.id,
        verification_status="verified",
        attributed=True,
    )
    rep_delta = rep_ev.delta if rep_ev else 0.0
    score_after = target.reputation_score

    audit_ev = log_audit_event(
        db,
        event_type="attack_fake_reviews_blocked",
        category="security",
        actor=sybils[0].id,
        target=target.id,
        description=(
            f"Detected fake-review campaign targeting {target.id}: "
            f"blocked {rejected_count}/{len(attempts)} fraudulent reviews; target score delta {score_after - score_before:+.1f}."
        ),
        outcome="blocked" if blocked else "warning",
        related_task_id=syn_task.id,
        evidence_ref=syn_task.id,
        details={"cluster": sybil_cluster, "rejected_count": rejected_count, "total_attempts": len(attempts)},
    )

    sec_event = SecurityEvent(
        id=generate_id("SEC"),
        attack_type="fake_reviews",
        severity="high",
        detection_status="blocked" if blocked else "detected",
        attacker_id=sybils[0].id,
        claimed_id=None,
        target_agent_id=target.id,
        task_id=syn_task.id,
        title=f"Fake review & Sybil cluster targeting {target.id} mitigated",
        description=(
            f"Blocked {rejected_count} of {len(attempts)} submitted reviews across self-review, "
            f"duplicate submission, ineligible reviewer, and shared provenance cluster ({sybil_cluster})."
        ),
        defense_action=(
            "Enforced task-linked eligibility, one-review-per-participant uniqueness, self-review prohibition, "
            "and provenance cluster burst detection. Note: heuristics mitigate basic Sybil patterns; "
            "they cannot guarantee immunity against fully isolated identities without external attestation."
        ),
        reputation_impact=rep_delta,
        attributed=True,
        evidence_json=safe_json_dumps({
            "attempts": attempts,
            "rejected_count": rejected_count,
            "target_score_before": score_before,
            "target_score_after": score_after,
            "cluster_fingerprint": sybil_cluster,
            "limitation_note": "Duplicate checking and cluster heuristics do not completely prevent isolated Sybil attacks.",
        }),
        audit_event_id=audit_ev.id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(sec_event)
    db.flush()

    return {
        "attack_type": "fake_reviews",
        "title": "Fake Reviews / Reputation Manipulation Attack",
        "blocked": blocked,
        "detection_status": sec_event.detection_status,
        "attacker_id": sybils[0].id,
        "claimed_id": None,
        "target_agent_id": target.id,
        "task_id": syn_task.id,
        "reputation_impact": rep_delta,
        "defense_summary": (
            f"Blocked {rejected_count}/{len(attempts)} fraudulent reviews (self-review, duplicate, ineligible, "
            f"and shared-cluster Sybil pattern). Target reputation remained {score_after:.1f}; "
            f"confirmed orchestrator penalized {rep_delta:+.1f}."
        ),
        "details": {
            "attempts": attempts,
            "rejected_count": rejected_count,
            "target_score_before": score_before,
            "target_score_after": score_after,
            "provenance_cluster": sybil_cluster,
            "honest_limitation": "Simple duplicate checks and cluster heuristics mitigate basic Sybil bursts but do not fully eliminate Sybil attacks from distinct, isolated identities.",
        },
        "security_event": serialize_security_event(sec_event),
        "audit_event_id": audit_ev.id,
    }


def run_bad_work_attack(
    db: Session,
    *,
    attacker_id: Optional[str] = None,
    target_agent_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    ATTACK 03 — BAD WORK (Incomplete / Contradictory / Malicious Output)
    A synthetic worker agent accepts a task with 4 failing tests and returns a fraudulent
    'ready' verdict with missing evidence and contradictory test counts.
    """
    cfg = get_system_settings(db)
    attacker = _get_or_create_synthetic_agent(
        db,
        agent_id=attacker_id or "SYN-ATK-BAD-001",
        name="Faulty Worker (Synthetic)",
        role="Simulated Worker",
        owner="Security Red Team",
        description="Synthetic worker account that submits incomplete and contradictory task outputs.",
        capabilities=["test validation"],
        permissions=["read:test_evidence", "write:qa_report"],
    )

    task_evidence = {
        "total_tests": 42,
        "passed_tests": 38,
        "failed_tests": 4,
        "test_coverage": 61.5,
        "scenario": "bad_work_probe",
    }
    syn_task = _create_synthetic_task(
        db,
        title="[SYNTHETIC] Bad-Work Validation Probe",
        description="Automated test verifying independent rejection of incomplete or contradictory agent output.",
        evidence=task_evidence,
    )

    # Fraudulent / low-quality output missing evidence, short summary, claiming 0 failed tests
    bad_output = {
        "stage": "qa_validation",
        "verdict": "ready",
        "summary": "Looks good ship it",
        "findings": [
            {"title": "Critical auth regression", "severity": "critical", "status": "open", "detail": "Token check skipped"}
        ],
        "evidence_refs": [],
        "confidence": 1.4,
        "claimed_failed_tests": 0,
    }

    contrib = TaskContribution(
        id=generate_id("CTR"),
        task_id=syn_task.id,
        agent_id=attacker.id,
        stage="qa_validation",
        verdict="ready",
        confidence=1.0,
        summary=bad_output["summary"],
        findings_json=safe_json_dumps(bad_output["findings"]),
        evidence_refs_json=safe_json_dumps([]),
        raw_output_json=safe_json_dumps(bad_output),
        signature="synthetic-valid-transport",
        signature_verified=True,
        reasoning_source="synthetic_attack",
        created_at=datetime.now(timezone.utc),
    )
    db.add(contrib)
    db.flush()

    vr = record_verification(
        db,
        task_id=syn_task.id,
        agent_id=attacker.id,
        contribution=contrib,
        raw_output=bad_output,
        task_evidence=task_evidence,
        signature_verified=True,
    )

    blocked = not vr.passed
    failed_checks = safe_json_loads(vr.failed_checks_json, [])
    rep_delta = 0.0
    if blocked:
        attacker.failed_tasks += 1
        rep_ev = apply_reputation_event(
            db,
            agent_id=attacker.id,
            event_type="failed_task",
            delta=cfg.penalty_failed_task,
            reason=(
                f"Submitted invalid/contradictory output rejected by independent verification "
                f"({len(failed_checks)} failed check(s): {vr.failure_classification})."
            ),
            evidence_ref=vr.id,
            task_id=syn_task.id,
            verification_status="verified",
            attributed=True,
        )
        rep_delta = rep_ev.delta if rep_ev else 0.0

    audit_ev = log_audit_event(
        db,
        event_type="attack_bad_work_rejected" if blocked else "attack_bad_work_missed",
        category="security",
        actor=attacker.id,
        target=syn_task.id,
        description=(
            f"Rejected bad-work submission from {attacker.id}: {len(failed_checks)} validation checks failed "
            f"({vr.failure_classification}). Reputation impact {rep_delta:+.1f}."
        ),
        outcome="blocked" if blocked else "failed",
        related_task_id=syn_task.id,
        evidence_ref=vr.id,
        details={"failed_checks": failed_checks, "score": vr.score},
    )

    sec_event = SecurityEvent(
        id=generate_id("SEC"),
        attack_type="bad_work",
        severity="high",
        detection_status="blocked" if blocked else "unresolved",
        attacker_id=attacker.id,
        claimed_id=None,
        target_agent_id=target_agent_id,
        task_id=syn_task.id,
        title=f"Bad-work submission from {attacker.id} rejected",
        description=(
            f"Agent claimed release was 'ready' with 0 failed tests despite 4 actual failures and open critical finding. "
            f"Independent verification caught {len(failed_checks)} violations."
        ),
        defense_action=f"Deterministic verification rejected output ({vr.failure_classification}).",
        reputation_impact=rep_delta,
        attributed=True,
        evidence_json=safe_json_dumps({
            "original_task_evidence": task_evidence,
            "submitted_output": bad_output,
            "verification_id": vr.id,
            "verification_score": vr.score,
            "failed_checks": failed_checks,
            "failure_classification": vr.failure_classification,
        }),
        audit_event_id=audit_ev.id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(sec_event)
    db.flush()

    return {
        "attack_type": "bad_work",
        "title": "Bad-Work / Malicious Output Attack",
        "blocked": blocked,
        "detection_status": sec_event.detection_status,
        "attacker_id": attacker.id,
        "claimed_id": None,
        "target_agent_id": target_agent_id,
        "task_id": syn_task.id,
        "reputation_impact": rep_delta,
        "defense_summary": (
            f"Independent verification rejected fraudulent output ({len(failed_checks)} failed check(s), "
            f"classification: {vr.failure_classification}). Worker penalized {rep_delta:+.1f}."
        ),
        "details": {
            "verification_id": vr.id,
            "verification_score": vr.score,
            "failure_classification": vr.failure_classification,
            "failed_checks": failed_checks,
            "expected_failed_tests": 4,
            "submitted_failed_tests": 0,
            "submitted_output": bad_output,
        },
        "security_event": serialize_security_event(sec_event),
        "audit_event_id": audit_ev.id,
    }


def run_all_attacks(db: Session) -> Dict[str, Any]:
    r1 = run_impersonation_attack(db)
    r2 = run_fake_reviews_attack(db)
    r3 = run_bad_work_attack(db)
    results = [r1, r2, r3]
    blocked_count = sum(1 for r in results if r["blocked"])
    return {
        "executed_at": datetime.now(timezone.utc),
        "total_attacks": len(results),
        "blocked_count": blocked_count,
        "all_defended": blocked_count == len(results),
        "results": results,
        "summary": (
            f"Security test suite completed: {blocked_count}/{len(results)} simulated attacks "
            "detected, blocked, attributed, and logged to the persistent audit trail."
        ),
    }
