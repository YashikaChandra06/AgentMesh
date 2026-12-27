from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.task import TaskContribution, VerificationResult
from app.services.audit_service import generate_id, log_audit_event
from app.utils.validators import REQUIRED_CONTRIBUTION_FIELDS, VALID_VERDICTS, safe_json_dumps


def verify_contribution_payload(
    *,
    raw_output: Dict[str, Any],
    task_evidence: Optional[Dict[str, Any]] = None,
    signature_verified: bool = True,
    require_findings: bool = True,
) -> Dict[str, Any]:
    """
    Deterministic independent verification of an agent's output.
    Checks schema completeness, field types, evidence presence, signature integrity,
    and task-specific consistency assertions.
    """
    checks: List[Dict[str, Any]] = []
    failed_checks: List[str] = []

    def add_check(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "passed": passed, "detail": detail})
        if not passed:
            failed_checks.append(f"{name}: {detail}")

    # 1. Cryptographic signature verification
    add_check(
        "signature_integrity",
        signature_verified,
        "Contribution signature verified against registered identity."
        if signature_verified
        else "Contribution lacks a valid cryptographic signature.",
    )

    # 2. Required schema fields
    missing_fields = [f for f in REQUIRED_CONTRIBUTION_FIELDS if f not in raw_output]
    add_check(
        "required_fields",
        len(missing_fields) == 0,
        "All required structured fields are present."
        if not missing_fields
        else f"Missing required fields: {', '.join(missing_fields)}.",
    )

    # 3. Verdict validity
    verdict = str(raw_output.get("verdict", "")).strip().lower()
    add_check(
        "valid_verdict",
        verdict in VALID_VERDICTS,
        f"Verdict '{verdict}' is valid."
        if verdict in VALID_VERDICTS
        else f"Invalid or empty verdict '{verdict}'. Expected one of: {', '.join(sorted(VALID_VERDICTS))}.",
    )

    # 4. Substantive summary check
    summary = str(raw_output.get("summary", "")).strip()
    add_check(
        "substantive_summary",
        len(summary) >= 24,
        f"Summary length ({len(summary)} chars) meets minimum depth."
        if len(summary) >= 24
        else f"Summary is too short or empty ({len(summary)} chars; minimum 24 required).",
    )

    # 5. Findings structure check
    findings = raw_output.get("findings")
    findings_ok = isinstance(findings, list) and (len(findings) > 0 if require_findings else True)
    malformed_findings = False
    if isinstance(findings, list):
        for f in findings:
            if not isinstance(f, dict) or not f.get("title") or not f.get("detail"):
                malformed_findings = True
                break
    add_check(
        "structured_findings",
        findings_ok and not malformed_findings,
        f"{len(findings) if isinstance(findings, list) else 0} structured finding(s) validated."
        if (findings_ok and not malformed_findings)
        else "Findings list is missing, empty, or contains malformed entries (title/detail required).",
    )

    # 6. Evidence reference check
    evidence_refs = raw_output.get("evidence_refs")
    ev_ok = (
        isinstance(evidence_refs, list)
        and len(evidence_refs) > 0
        and all(isinstance(r, str) and len(r.strip()) >= 3 for r in evidence_refs)
    )
    add_check(
        "evidence_references",
        ev_ok,
        f"{len(evidence_refs) if isinstance(evidence_refs, list) else 0} evidence reference(s) attached."
        if ev_ok
        else "No verifiable evidence references provided.",
    )

    # 7. Confidence range check
    confidence = raw_output.get("confidence")
    conf_ok = isinstance(confidence, (int, float)) and 0.0 <= float(confidence) <= 1.0
    add_check(
        "confidence_bounds",
        conf_ok,
        f"Confidence score {confidence} within [0.0, 1.0]."
        if conf_ok
        else f"Confidence value '{confidence}' is missing or outside [0.0, 1.0].",
    )

    # 8. Task-specific consistency assertion (contradictory claims / fabricated pass)
    consistency_ok = True
    consistency_msg = "Verdict aligns with structured findings and submitted evidence."
    if isinstance(findings, list):
        has_critical_fail = any(
            isinstance(f, dict)
            and str(f.get("severity", "")).lower() == "critical"
            and str(f.get("status", "open")).lower() != "resolved"
            for f in findings
        )
        if has_critical_fail and verdict in {"pass", "ready"}:
            consistency_ok = False
            consistency_msg = (
                "Contradictory output: agent returned a passing/ready verdict despite reporting open critical finding(s)."
            )

    if consistency_ok and task_evidence:
        failed_tests = int(task_evidence.get("failed_tests", 0) or 0)
        if raw_output.get("claimed_failed_tests") is not None:
            claimed_failed = int(raw_output.get("claimed_failed_tests") or 0)
            if claimed_failed != failed_tests:
                consistency_ok = False
                consistency_msg = (
                    f"Evidence mismatch: agent claimed {claimed_failed} failed tests, "
                    f"but task evidence records {failed_tests} failed tests."
                )
        if failed_tests > 0 and raw_output.get("stage") == "qa_validation" and verdict in {"pass", "ready"}:
            consistency_ok = False
            consistency_msg = (
                f"Contradictory QA output: reported '{verdict}' despite {failed_tests} failing test(s) in task evidence."
            )

    add_check("consistency_assertion", consistency_ok, consistency_msg)

    passed_count = sum(1 for c in checks if c["passed"])
    score = round((passed_count / len(checks)) * 100.0, 1) if checks else 0.0
    passed = len(failed_checks) == 0

    failure_classification: Optional[str] = None
    if not passed:
        if not signature_verified:
            failure_classification = "signature_invalid"
        elif not consistency_ok:
            failure_classification = "evidence_contradiction"
        elif missing_fields or not findings_ok or malformed_findings:
            failure_classification = "schema_incomplete"
        elif not ev_ok:
            failure_classification = "missing_evidence"
        else:
            failure_classification = "validation_failure"

    return {
        "passed": passed,
        "score": score,
        "checks": checks,
        "failed_checks": failed_checks,
        "failure_classification": failure_classification,
        "summary": (
            f"All {len(checks)} independent verification checks passed ({score:.0f}%)."
            if passed
            else f"Verification failed ({len(failed_checks)} of {len(checks)} checks failed: {failure_classification})."
        ),
    }


def record_verification(
    db: Session,
    *,
    task_id: str,
    agent_id: str,
    contribution: Optional[TaskContribution],
    raw_output: Dict[str, Any],
    task_evidence: Optional[Dict[str, Any]] = None,
    signature_verified: bool = True,
) -> VerificationResult:
    outcome = verify_contribution_payload(
        raw_output=raw_output,
        task_evidence=task_evidence,
        signature_verified=signature_verified,
    )

    vr = VerificationResult(
        id=generate_id("VER"),
        task_id=task_id,
        contribution_id=contribution.id if contribution else None,
        agent_id=agent_id,
        passed=outcome["passed"],
        score=outcome["score"],
        checks_json=safe_json_dumps(outcome["checks"]),
        failed_checks_json=safe_json_dumps(outcome["failed_checks"]),
        failure_classification=outcome["failure_classification"],
        summary=outcome["summary"],
        created_at=datetime.now(timezone.utc),
    )
    db.add(vr)
    db.flush()

    log_audit_event(
        db,
        event_type="output_verified" if vr.passed else "output_rejected",
        category="verification",
        actor="VERIFICATION-SERVICE",
        target=agent_id,
        description=vr.summary,
        outcome="success" if vr.passed else "blocked",
        related_task_id=task_id,
        evidence_ref=vr.id,
        details={
            "score": vr.score,
            "failure_classification": vr.failure_classification,
            "failed_checks": outcome["failed_checks"],
        },
    )
    return vr
