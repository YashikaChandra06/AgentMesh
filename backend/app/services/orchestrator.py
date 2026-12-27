from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.qa_agent import QAAgent
from app.agents.requirements_agent import RequirementsAgent
from app.agents.security_agent import SecurityAgent
from app.models.agent import Agent
from app.models.message import AgentMessage
from app.models.reputation import ReputationEvent
from app.models.task import (
    DiscoveryResult,
    Task,
    TaskAssignment,
    TaskContribution,
    VerificationResult,
)
from app.schemas.task import TaskCreate
from app.services.audit_service import generate_id, get_system_settings, log_audit_event
from app.services.discovery_engine import match_agents_for_task
from app.services.identity_service import (
    COORDINATOR_ID,
    sign_agent_message,
    verify_and_record_message,
)
from app.services.trust_engine import apply_reputation_event
from app.services.verification_service import record_verification
from app.utils.validators import safe_json_dumps, safe_json_loads

DEFAULT_STEPS = [
    {"step": 1, "key": "submission", "label": "Task Submission", "status": "completed"},
    {"step": 2, "key": "discovery", "label": "Autonomous Discovery", "status": "pending"},
    {"step": 3, "key": "assignment", "label": "Agent Assignment", "status": "pending"},
    {"step": 4, "key": "execution", "label": "Collaborative Execution", "status": "pending"},
    {"step": 5, "key": "verification", "label": "Independent Verification", "status": "pending"},
    {"step": 6, "key": "decision", "label": "Final Decision", "status": "pending"},
    {"step": 7, "key": "reputation", "label": "Reputation Update", "status": "pending"},
    {"step": 8, "key": "audit", "label": "Audit Finalization", "status": "pending"},
]

AGENT_IMPLS = {
    "AGENT-REQ-001": RequirementsAgent(),
    "AGENT-SEC-002": SecurityAgent(),
    "AGENT-QA-003": QAAgent(),
}


def _select_agent_impl(agent: Agent):
    if agent.id in AGENT_IMPLS:
        return AGENT_IMPLS[agent.id]
    caps = " ".join(safe_json_loads(agent.capabilities_json, [])).lower()
    if any(k in caps for k in ("security", "permission", "risk")):
        return SecurityAgent()
    if any(k in caps for k in ("test", "quality", "qa", "evidence")):
        return QAAgent()
    return RequirementsAgent()


def _get_step_states(task: Task) -> List[Dict[str, Any]]:
    states = safe_json_loads(task.step_states_json, [])
    if not states:
        return [dict(s) for s in DEFAULT_STEPS]
    return states


def _set_step_status(task: Task, step_num: int, status: str, detail: str = "") -> None:
    states = _get_step_states(task)
    now_iso = datetime.now(timezone.utc).isoformat()
    for s in states:
        if s["step"] == step_num:
            s["status"] = status
            if detail:
                s["detail"] = detail
            s["updated_at"] = now_iso
            break
    task.step_states_json = safe_json_dumps(states)
    if status in {"completed", "verified"} and step_num > task.current_step:
        task.current_step = step_num


def create_task(db: Session, payload: TaskCreate, *, is_synthetic: bool = False) -> Task:
    task_id = generate_id("TASK")
    steps = [dict(s) for s in DEFAULT_STEPS]
    steps[0]["updated_at"] = datetime.now(timezone.utc).isoformat()
    steps[0]["detail"] = f"Submitted by {payload.created_by} ({payload.priority} priority)."

    task = Task(
        id=task_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        required_capabilities_json=safe_json_dumps(payload.required_capabilities),
        extracted_capabilities_json=safe_json_dumps([]),
        priority=payload.priority,
        constraints=payload.constraints.strip(),
        expected_output=payload.expected_output.strip(),
        evidence_payload_json=safe_json_dumps(payload.evidence_payload),
        status="submitted",
        current_step=1,
        total_steps=8,
        step_states_json=safe_json_dumps(steps),
        human_approval_status="pending",
        is_synthetic=is_synthetic,
        created_by=payload.created_by,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(task)
    db.flush()

    log_audit_event(
        db,
        event_type="task_submitted",
        category="task",
        actor=payload.created_by,
        target=task.id,
        description=f"Submitted task '{task.title}' ({task.priority} priority).",
        outcome="success",
        related_task_id=task.id,
        evidence_ref=task.id,
        details={"required_capabilities": payload.required_capabilities},
    )

    if payload.auto_discover:
        run_discovery_step(db, task)

    return task


def run_discovery_step(db: Session, task: Task) -> Dict[str, Any]:
    req_caps = safe_json_loads(task.required_capabilities_json, [])
    result = match_agents_for_task(
        db,
        task_id=task.id,
        title=task.title,
        description=task.description,
        required_capabilities=req_caps,
        constraints=task.constraints,
        expected_output=task.expected_output,
        include_synthetic=task.is_synthetic,
        persist=True,
    )
    task.extracted_capabilities_json = safe_json_dumps(result["required_capabilities"])
    task.status = "discovered"
    _set_step_status(
        task,
        2,
        "completed",
        f"Matched {len(result['matched_agents'])} eligible agent(s), rejected {len(result['rejected_agents'])}.",
    )
    task.updated_at = datetime.now(timezone.utc)
    db.flush()
    return result


def _assign_discovered_agents(db: Session, task: Task) -> List[TaskAssignment]:
    existing = db.query(TaskAssignment).filter(TaskAssignment.task_id == task.id).all()
    if existing:
        return existing

    latest_discovery = (
        db.query(DiscoveryResult)
        .filter(DiscoveryResult.task_id == task.id)
        .order_by(DiscoveryResult.created_at.desc())
        .first()
    )
    if latest_discovery is None:
        run_discovery_step(db, task)
        latest_discovery = (
            db.query(DiscoveryResult)
            .filter(DiscoveryResult.task_id == task.id)
            .order_by(DiscoveryResult.created_at.desc())
            .first()
        )

    matched = safe_json_loads(latest_discovery.matched_agents_json, []) if latest_discovery else []
    assignments: List[TaskAssignment] = []

    for m in matched:
        assignment = TaskAssignment(
            id=generate_id("ASN"),
            task_id=task.id,
            agent_id=m["agent_id"],
            assigned_role=m["role"],
            matched_capabilities_json=safe_json_dumps(m["matched_capabilities"]),
            match_score=m["match_score"],
            composite_score=m["composite_score"],
            status="assigned",
            selection_reason=m["selection_reason"],
            started_at=datetime.now(timezone.utc),
        )
        db.add(assignment)
        assignments.append(assignment)

        log_audit_event(
            db,
            event_type="agent_assigned",
            category="task",
            actor=COORDINATOR_ID,
            target=m["agent_id"],
            description=f"Assigned {m['name']} ({m['agent_id']}) to task {task.id} (score {m['composite_score']:.1f}).",
            outcome="success",
            related_task_id=task.id,
            evidence_ref=assignment.id,
            details={"match_score": m["match_score"], "matched_capabilities": m["matched_capabilities"]},
        )

    db.flush()
    _set_step_status(
        task,
        3,
        "completed" if assignments else "failed",
        f"Assigned {len(assignments)} verified agent(s).",
    )
    return assignments


def execute_task(
    db: Session,
    task: Task,
    *,
    max_steps: Optional[int] = None,
    actor: str = "Human Operator",
) -> Task:
    """
    Execute task orchestration safely with persistent step-by-step state.
    Respects 'paused' and 'cancelled' states before executing every step.
    Preserves all completed contributions and verifications.
    """
    if task.status == "cancelled":
        raise ValueError("Task has been cancelled and cannot execute further.")
    if task.status == "paused":
        raise ValueError("Task is currently paused. Resume execution before continuing.")
    if task.status in {"completed", "rejected"}:
        return task

    if not task.started_at:
        task.started_at = datetime.now(timezone.utc)

    steps_executed = 0

    def should_stop() -> bool:
        db.refresh(task)
        if task.status in {"paused", "cancelled"}:
            return True
        if max_steps is not None and steps_executed >= max_steps:
            return True
        return False

    # Step 2: Discovery
    if task.current_step < 2 and not should_stop():
        run_discovery_step(db, task)
        steps_executed += 1

    # Step 3: Assignment
    assignments = db.query(TaskAssignment).filter(TaskAssignment.task_id == task.id).all()
    if task.current_step < 3 and not should_stop():
        assignments = _assign_discovered_agents(db, task)
        if not assignments:
            task.status = "needs_human_review"
            task.final_decision = "NEEDS HUMAN REVIEW"
            task.final_summary = "No eligible verified agents matched the required capabilities."
            db.flush()
            return task
        steps_executed += 1

    task_data = {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "constraints": task.constraints,
        "expected_output": task.expected_output,
        "evidence_payload": safe_json_loads(task.evidence_payload_json, {}),
    }

    # Step 4: Collaborative Execution (skip agents that already submitted contributions)
    if task.current_step < 4 and not should_stop():
        task.status = "executing"
        _set_step_status(task, 4, "in_progress", "Running assigned specialist agents.")
        db.flush()

        existing_contribs = {
            c.agent_id: c
            for c in db.query(TaskContribution).filter(TaskContribution.task_id == task.id).all()
        }

        prev_agent_id: Optional[str] = None
        for idx, assignment in enumerate(assignments):
            db.refresh(task)
            if task.status in {"paused", "cancelled"}:
                assignment.status = task.status
                db.flush()
                return task

            if assignment.agent_id in existing_contribs:
                prev_agent_id = assignment.agent_id
                continue

            agent = db.query(Agent).filter(Agent.id == assignment.agent_id).first()
            if agent is None or agent.status != "active":
                assignment.status = "failed"
                continue

            assignment.status = "running"
            db.flush()

            impl = _select_agent_impl(agent)
            output = impl.analyze(task_data)

            # Sign the contribution payload with the agent's real HMAC-SHA256 secret
            payload_for_sig = {
                "task_id": task.id,
                "stage": output["stage"],
                "verdict": output["verdict"],
                "summary": output["summary"],
                "evidence_refs": output["evidence_refs"],
            }
            signature, _ = sign_agent_message(
                db,
                sender_agent=agent,
                recipient_id=COORDINATOR_ID,
                payload=payload_for_sig,
            )
            msg, sig_ok, _ = verify_and_record_message(
                db,
                task_id=task.id,
                actual_sender_id=agent.id,
                claimed_sender_id=agent.id,
                recipient_id=COORDINATOR_ID,
                message_type="collaboration",
                content=f"[{output['verdict'].upper()}] {output['summary']}",
                payload=payload_for_sig,
                signature=signature,
            )

            # Signed peer handoff message to next agent in collaboration chain
            if prev_agent_id is not None:
                handoff_payload = {
                    "task_id": task.id,
                    "handoff_from": prev_agent_id,
                    "handoff_to": agent.id,
                    "stage": output["stage"],
                }
                prev_agent = db.query(Agent).filter(Agent.id == prev_agent_id).first()
                if prev_agent is not None:
                    h_sig, _ = sign_agent_message(
                        db,
                        sender_agent=prev_agent,
                        recipient_id=agent.id,
                        payload=handoff_payload,
                    )
                    verify_and_record_message(
                        db,
                        task_id=task.id,
                        actual_sender_id=prev_agent.id,
                        claimed_sender_id=prev_agent.id,
                        recipient_id=agent.id,
                        message_type="handoff",
                        content=f"Shared signed context with {agent.name} for {output['stage'].replace('_', ' ')}.",
                        payload=handoff_payload,
                        signature=h_sig,
                    )

            contrib = TaskContribution(
                id=generate_id("CTR"),
                task_id=task.id,
                agent_id=agent.id,
                stage=output["stage"],
                verdict=output["verdict"],
                confidence=float(output["confidence"]),
                summary=output["summary"],
                findings_json=safe_json_dumps(output["findings"]),
                evidence_refs_json=safe_json_dumps(output["evidence_refs"]),
                raw_output_json=safe_json_dumps(output),
                signature=signature,
                signature_verified=sig_ok,
                reasoning_source=output.get("reasoning_source", "deterministic"),
                created_at=datetime.now(timezone.utc),
            )
            db.add(contrib)
            assignment.status = "completed"
            assignment.completed_at = datetime.now(timezone.utc)
            agent.last_active_at = datetime.now(timezone.utc)
            prev_agent_id = agent.id
            db.flush()

            log_audit_event(
                db,
                event_type="agent_contribution",
                category="collaboration",
                actor=agent.id,
                target=task.id,
                description=f"{agent.name} submitted signed {output['stage']} contribution (verdict: {output['verdict']}).",
                outcome="success" if output["verdict"] == "pass" else "warning",
                related_task_id=task.id,
                evidence_ref=contrib.id,
                details={"message_id": msg.id, "signature_verified": sig_ok, "confidence": output["confidence"]},
            )

        _set_step_status(
            task,
            4,
            "completed",
            f"Collected {len(assignments)} cryptographically signed agent contribution(s).",
        )
        steps_executed += 1
        db.flush()

    # Step 5: Independent Verification
    if task.current_step < 5 and not should_stop():
        task.status = "verifying"
        _set_step_status(task, 5, "in_progress", "Running deterministic schema & consistency checks.")
        db.flush()

        contributions = db.query(TaskContribution).filter(TaskContribution.task_id == task.id).all()
        existing_ver_ids = {
            v.contribution_id
            for v in db.query(VerificationResult).filter(VerificationResult.task_id == task.id).all()
        }
        for c in contributions:
            if c.id in existing_ver_ids:
                continue
            raw_output = safe_json_loads(c.raw_output_json, {})
            vr = record_verification(
                db,
                task_id=task.id,
                agent_id=c.agent_id,
                contribution=c,
                raw_output=raw_output,
                task_evidence=task_data["evidence_payload"],
                signature_verified=c.signature_verified,
            )
            asn = (
                db.query(TaskAssignment)
                .filter(TaskAssignment.task_id == task.id, TaskAssignment.agent_id == c.agent_id)
                .first()
            )
            if asn:
                asn.status = "verified" if vr.passed else "failed"

        verifications = db.query(VerificationResult).filter(VerificationResult.task_id == task.id).all()
        passed_cnt = sum(1 for v in verifications if v.passed)
        _set_step_status(
            task,
            5,
            "completed",
            f"Independently verified {passed_cnt}/{len(verifications)} contribution(s).",
        )
        steps_executed += 1
        db.flush()

    # Step 6: Final Decision
    if task.current_step < 6 and not should_stop():
        contributions = db.query(TaskContribution).filter(TaskContribution.task_id == task.id).all()
        verifications = db.query(VerificationResult).filter(VerificationResult.task_id == task.id).all()

        any_ver_failed = any(not v.passed for v in verifications)
        verdicts = [c.verdict.lower() for c in contributions]
        any_fail = any(v in {"fail", "not_ready"} for v in verdicts)
        any_warn = any(v in {"warning", "needs_review"} for v in verdicts)

        if any_ver_failed or any_fail:
            decision = "NOT READY"
            summary = (
                "Collaborative assessment determined the release is NOT READY. "
                "One or more agents reported critical/high blockers or failed independent verification. "
                "Remediate all open findings before promoting to production."
            )
        elif any_warn:
            decision = "NEEDS HUMAN REVIEW"
            summary = (
                "All submitted outputs passed independent verification, but warning-level gaps remain. "
                "A human operator must review open findings and explicitly approve or reject this release."
            )
        else:
            decision = "READY FOR RELEASE"
            summary = (
                "All assigned agents returned verified PASS verdicts across requirements, security, "
                "and QA validation checks. Release package satisfies readiness gates."
            )

        task.final_decision = decision
        task.final_summary = summary
        _set_step_status(task, 6, "completed", f"Final decision: {decision}.")
        steps_executed += 1

        log_audit_event(
            db,
            event_type="task_decision",
            category="task",
            actor=COORDINATOR_ID,
            target=task.id,
            description=f"Generated release decision '{decision}' for task '{task.title}'.",
            outcome="success" if decision == "READY FOR RELEASE" else ("warning" if decision == "NEEDS HUMAN REVIEW" else "blocked"),
            related_task_id=task.id,
            evidence_ref=task.id,
            details={"verdicts": {c.agent_id: c.verdict for c in contributions}},
        )
        db.flush()

    # Step 7: Reputation Update
    if task.current_step < 7 and not should_stop():
        cfg = get_system_settings(db)
        verifications = db.query(VerificationResult).filter(VerificationResult.task_id == task.id).all()
        updated_agents = 0

        for vr in verifications:
            agent = db.query(Agent).filter(Agent.id == vr.agent_id).first()
            if agent is None:
                continue
            already_rewarded = (
                db.query(ReputationEvent)
                .filter(ReputationEvent.task_id == task.id, ReputationEvent.agent_id == vr.agent_id)
                .first()
            )
            if already_rewarded is not None:
                continue

            if vr.passed:
                agent.completed_tasks += 1
                agent.total_verifications_passed += 1
                apply_reputation_event(
                    db,
                    agent_id=agent.id,
                    event_type="verified_task",
                    delta=cfg.reward_verified_task,
                    reason=f"Verified collaboration output ({vr.score:.0f}% check score) on task '{task.title}'.",
                    evidence_ref=vr.id,
                    task_id=task.id,
                    verification_status="verified",
                )
            else:
                agent.failed_tasks += 1
                apply_reputation_event(
                    db,
                    agent_id=agent.id,
                    event_type="failed_task",
                    delta=cfg.penalty_failed_task,
                    reason=f"Output failed independent verification ({vr.failure_classification}) on task '{task.title}'.",
                    evidence_ref=vr.id,
                    task_id=task.id,
                    verification_status="verified",
                )
            updated_agents += 1

        _set_step_status(
            task,
            7,
            "completed",
            f"Updated reputation for {updated_agents} participating agent(s) from verified outcomes.",
        )
        steps_executed += 1
        db.flush()

    # Step 8: Audit Finalization
    if task.current_step < 8 and not should_stop():
        task.completed_at = datetime.now(timezone.utc)
        task.status = "needs_human_review" if task.final_decision == "NEEDS HUMAN REVIEW" else "completed"
        _set_step_status(task, 8, "completed", "Complete lifecycle recorded in persistent audit trail.")
        log_audit_event(
            db,
            event_type="task_completed",
            category="task",
            actor=COORDINATOR_ID,
            target=task.id,
            description=f"Task '{task.title}' finalized with status '{task.status}' and decision '{task.final_decision}'.",
            outcome="success" if task.final_decision == "READY FOR RELEASE" else "warning",
            related_task_id=task.id,
            evidence_ref=task.id,
        )
        db.flush()

    return task


def pause_task(db: Session, task: Task, reason: str, actor: str = "Human Operator") -> Task:
    if task.status in {"completed", "cancelled", "rejected"}:
        raise ValueError(f"Cannot pause task in terminal state '{task.status}'.")
    task.status = "paused"
    task.human_notes = reason or task.human_notes
    task.updated_at = datetime.now(timezone.utc)
    db.flush()
    log_audit_event(
        db,
        event_type="task_paused",
        category="control",
        actor=actor,
        target=task.id,
        description=f"Execution paused by {actor}: {reason or 'Operator hold'}",
        outcome="warning",
        related_task_id=task.id,
        evidence_ref=task.id,
    )
    return task


def resume_task(db: Session, task: Task, reason: str, actor: str = "Human Operator") -> Task:
    if task.status != "paused":
        raise ValueError(f"Only paused tasks can be resumed (current status: '{task.status}').")
    task.status = "executing" if task.current_step >= 3 else "discovered" if task.current_step >= 2 else "submitted"
    task.human_notes = reason or task.human_notes
    task.updated_at = datetime.now(timezone.utc)
    db.flush()
    log_audit_event(
        db,
        event_type="task_resumed",
        category="control",
        actor=actor,
        target=task.id,
        description=f"Execution resumed by {actor} from step {task.current_step + 1}.",
        outcome="success",
        related_task_id=task.id,
        evidence_ref=task.id,
    )
    return execute_task(db, task, actor=actor)


def cancel_task(db: Session, task: Task, reason: str, actor: str = "Human Operator") -> Task:
    if task.status == "cancelled":
        return task
    task.status = "cancelled"
    task.final_decision = task.final_decision or "CANCELLED"
    task.human_notes = reason or task.human_notes
    task.completed_at = datetime.now(timezone.utc)
    task.updated_at = datetime.now(timezone.utc)
    for asn in db.query(TaskAssignment).filter(TaskAssignment.task_id == task.id, TaskAssignment.status.in_(["assigned", "running", "paused"])).all():
        asn.status = "cancelled"
    db.flush()
    log_audit_event(
        db,
        event_type="task_cancelled",
        category="control",
        actor=actor,
        target=task.id,
        description=f"Task cancelled by {actor}: {reason or 'Cancelled by operator'}",
        outcome="warning",
        related_task_id=task.id,
        evidence_ref=task.id,
    )
    return task


def approve_task(db: Session, task: Task, reviewer: str, notes: str) -> Task:
    task.human_approval_status = "approved"
    task.human_reviewer = reviewer
    task.human_notes = notes
    if task.status == "needs_human_review":
        task.status = "completed"
    task.updated_at = datetime.now(timezone.utc)
    db.flush()
    log_audit_event(
        db,
        event_type="task_approved",
        category="control",
        actor=reviewer,
        target=task.id,
        description=f"Human approval granted for task '{task.title}': {notes or 'Approved.'}",
        outcome="success",
        related_task_id=task.id,
        evidence_ref=task.id,
    )
    return task


def reject_task(db: Session, task: Task, reviewer: str, notes: str) -> Task:
    task.human_approval_status = "rejected"
    task.human_reviewer = reviewer
    task.human_notes = notes
    task.status = "rejected"
    task.final_decision = "NOT READY"
    task.updated_at = datetime.now(timezone.utc)
    db.flush()
    log_audit_event(
        db,
        event_type="task_rejected",
        category="control",
        actor=reviewer,
        target=task.id,
        description=f"Task rejected by human reviewer {reviewer}: {notes or 'Rejected.'}",
        outcome="warning",
        related_task_id=task.id,
        evidence_ref=task.id,
    )
    return task


def serialize_task_summary(db: Session, task: Task) -> Dict[str, Any]:
    assignments = db.query(TaskAssignment).filter(TaskAssignment.task_id == task.id).all()
    agents_map = {a.id: a for a in db.query(Agent).filter(Agent.id.in_([x.agent_id for x in assignments])).all()} if assignments else {}
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "required_capabilities": safe_json_loads(task.required_capabilities_json, []),
        "extracted_capabilities": safe_json_loads(task.extracted_capabilities_json, []),
        "priority": task.priority,
        "constraints": task.constraints,
        "expected_output": task.expected_output,
        "status": task.status,
        "current_step": task.current_step,
        "total_steps": task.total_steps,
        "step_states": _get_step_states(task),
        "final_decision": task.final_decision,
        "final_summary": task.final_summary,
        "human_approval_status": task.human_approval_status,
        "human_reviewer": task.human_reviewer,
        "human_notes": task.human_notes,
        "assigned_agents": [
            {
                "agent_id": asn.agent_id,
                "name": agents_map[asn.agent_id].name if asn.agent_id in agents_map else asn.agent_id,
                "role": asn.assigned_role,
                "status": asn.status,
                "match_score": asn.match_score,
                "composite_score": asn.composite_score,
                "matched_capabilities": safe_json_loads(asn.matched_capabilities_json, []),
                "selection_reason": asn.selection_reason,
                "reputation_score": round(agents_map[asn.agent_id].reputation_score, 2) if asn.agent_id in agents_map else 0.0,
            }
            for asn in assignments
        ],
        "is_synthetic": task.is_synthetic,
        "created_by": task.created_by,
        "created_at": task.created_at,
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "updated_at": task.updated_at,
    }


def serialize_task_detail(db: Session, task: Task) -> Dict[str, Any]:
    base = serialize_task_summary(db, task)
    dr = (
        db.query(DiscoveryResult)
        .filter(DiscoveryResult.task_id == task.id)
        .order_by(DiscoveryResult.created_at.desc())
        .first()
    )
    contributions = (
        db.query(TaskContribution)
        .filter(TaskContribution.task_id == task.id)
        .order_by(TaskContribution.created_at.asc())
        .all()
    )
    verifications = (
        db.query(VerificationResult)
        .filter(VerificationResult.task_id == task.id)
        .order_by(VerificationResult.created_at.asc())
        .all()
    )
    messages = (
        db.query(AgentMessage)
        .filter(AgentMessage.task_id == task.id)
        .order_by(AgentMessage.created_at.asc())
        .all()
    )
    rep_events = (
        db.query(ReputationEvent)
        .filter(ReputationEvent.task_id == task.id)
        .order_by(ReputationEvent.created_at.asc())
        .all()
    )
    agent_names = {a.id: a.name for a in db.query(Agent).all()}

    base["evidence_payload"] = safe_json_loads(task.evidence_payload_json, {})
    base["discovery_result"] = (
        {
            "id": dr.id,
            "required_capabilities": safe_json_loads(dr.required_capabilities_json, []),
            "matched_agents": safe_json_loads(dr.matched_agents_json, []),
            "rejected_agents": safe_json_loads(dr.rejected_agents_json, []),
            "algorithm_notes": dr.algorithm_notes,
            "created_at": dr.created_at,
        }
        if dr
        else None
    )
    base["contributions"] = [
        {
            "id": c.id,
            "agent_id": c.agent_id,
            "agent_name": agent_names.get(c.agent_id, c.agent_id),
            "stage": c.stage,
            "verdict": c.verdict,
            "confidence": c.confidence,
            "summary": c.summary,
            "findings": safe_json_loads(c.findings_json, []),
            "evidence_refs": safe_json_loads(c.evidence_refs_json, []),
            "signature_preview": c.signature[:20] + "..." if c.signature else "",
            "signature_verified": c.signature_verified,
            "reasoning_source": c.reasoning_source,
            "created_at": c.created_at,
        }
        for c in contributions
    ]
    base["verifications"] = [
        {
            "id": v.id,
            "agent_id": v.agent_id,
            "agent_name": agent_names.get(v.agent_id, v.agent_id),
            "contribution_id": v.contribution_id,
            "passed": v.passed,
            "score": v.score,
            "checks": safe_json_loads(v.checks_json, []),
            "failed_checks": safe_json_loads(v.failed_checks_json, []),
            "failure_classification": v.failure_classification,
            "summary": v.summary,
            "created_at": v.created_at,
        }
        for v in verifications
    ]
    base["messages"] = [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "sender_name": agent_names.get(m.sender_id, m.sender_id),
            "claimed_sender_id": m.claimed_sender_id,
            "recipient_id": m.recipient_id,
            "recipient_name": agent_names.get(m.recipient_id, m.recipient_id),
            "message_type": m.message_type,
            "content": m.content,
            "payload_hash": m.payload_hash[:16] + "...",
            "signature_verified": m.signature_verified,
            "verification_status": m.verification_status,
            "rejection_reason": m.rejection_reason,
            "created_at": m.created_at,
        }
        for m in messages
    ]
    base["reputation_events"] = [
        {
            "id": e.id,
            "agent_id": e.agent_id,
            "agent_name": agent_names.get(e.agent_id, e.agent_id),
            "event_type": e.event_type,
            "previous_score": e.previous_score,
            "delta": e.delta,
            "new_score": e.new_score,
            "reason": e.reason,
            "evidence_ref": e.evidence_ref,
            "verification_status": e.verification_status,
            "created_at": e.created_at,
        }
        for e in rep_events
    ]
    return base
