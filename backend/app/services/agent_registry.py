from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.message import AgentMessage
from app.models.reputation import ReputationEvent
from app.models.security import SecurityEvent
from app.models.task import TaskAssignment
from app.schemas.agent import AgentCreate, AgentUpdate
from app.services.audit_service import generate_id, get_system_settings, log_audit_event
from app.services.identity_service import issue_agent_identity
from app.utils.validators import safe_json_dumps, safe_json_loads, slug_id


def serialize_agent(agent: Agent) -> Dict[str, Any]:
    total = agent.completed_tasks + agent.failed_tasks
    success_rate = round((agent.completed_tasks / total) * 100.0, 1) if total > 0 else 100.0
    return {
        "id": agent.id,
        "name": agent.name,
        "role": agent.role,
        "owner": agent.owner,
        "description": agent.description,
        "responsibilities": safe_json_loads(agent.responsibilities_json, []),
        "capabilities": safe_json_loads(agent.capabilities_json, []),
        "permissions": safe_json_loads(agent.permissions_json, []),
        "public_fingerprint": agent.public_fingerprint,
        "identity_status": agent.identity_status,
        "status": agent.status,
        "is_synthetic": agent.is_synthetic,
        "reputation_score": round(agent.reputation_score, 2),
        "completed_tasks": agent.completed_tasks,
        "failed_tasks": agent.failed_tasks,
        "success_rate": success_rate,
        "total_verifications_passed": agent.total_verifications_passed,
        "created_at": agent.created_at,
        "updated_at": agent.updated_at,
        "last_active_at": agent.last_active_at,
    }


def register_agent(
    db: Session,
    payload: AgentCreate,
    *,
    is_synthetic: bool = False,
    origin_cluster: Optional[str] = None,
    actor: str = "Human Operator",
    initial_reputation_override: Optional[float] = None,
) -> Agent:
    cfg = get_system_settings(db)
    agent_id = payload.id.strip().upper() if payload.id else slug_id("AGENT", payload.name[:16] + "-" + generate_id("X")[-4:])

    if db.query(Agent).filter(Agent.id == agent_id).first() is not None:
        raise ValueError(f"Agent with ID '{agent_id}' is already registered.")

    secret, fingerprint = issue_agent_identity(agent_id)
    initial_rep = initial_reputation_override if initial_reputation_override is not None else cfg.initial_reputation

    agent = Agent(
        id=agent_id,
        name=payload.name.strip(),
        role=payload.role.strip(),
        owner=payload.owner.strip(),
        description=payload.description.strip(),
        responsibilities_json=safe_json_dumps(payload.responsibilities),
        capabilities_json=safe_json_dumps(payload.capabilities),
        permissions_json=safe_json_dumps(payload.permissions),
        signing_secret=secret,
        public_fingerprint=fingerprint,
        identity_status=payload.identity_status,
        status="active",
        is_synthetic=is_synthetic,
        origin_cluster=origin_cluster,
        reputation_score=initial_rep,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        last_active_at=datetime.now(timezone.utc),
    )
    db.add(agent)
    db.flush()

    db.add(
        ReputationEvent(
            id=generate_id("REP"),
            agent_id=agent.id,
            task_id=None,
            event_type="initial_seed",
            previous_score=initial_rep,
            delta=0.0,
            new_score=initial_rep,
            reason="Initial baseline reputation assigned upon cryptographic identity registration.",
            evidence_ref=fingerprint[:16],
            verification_status="verified",
            created_at=datetime.now(timezone.utc),
        )
    )

    log_audit_event(
        db,
        event_type="agent_registered",
        category="agent",
        actor=actor,
        target=agent.id,
        description=f"Registered agent '{agent.name}' ({agent.id}) with SHA-256 fingerprint {fingerprint[:16]}...",
        outcome="success",
        evidence_ref=fingerprint[:32],
        details={"capabilities": payload.capabilities, "permissions": payload.permissions, "is_synthetic": is_synthetic},
    )
    return agent


def update_agent(db: Session, agent: Agent, payload: AgentUpdate, actor: str = "Human Operator") -> Agent:
    changed_fields: List[str] = []
    if payload.name is not None:
        agent.name = payload.name.strip()
        changed_fields.append("name")
    if payload.role is not None:
        agent.role = payload.role.strip()
        changed_fields.append("role")
    if payload.owner is not None:
        agent.owner = payload.owner.strip()
        changed_fields.append("owner")
    if payload.description is not None:
        agent.description = payload.description.strip()
        changed_fields.append("description")
    if payload.responsibilities is not None:
        agent.responsibilities_json = safe_json_dumps(payload.responsibilities)
        changed_fields.append("responsibilities")
    if payload.capabilities is not None:
        agent.capabilities_json = safe_json_dumps(payload.capabilities)
        changed_fields.append("capabilities")
    if payload.permissions is not None:
        agent.permissions_json = safe_json_dumps(payload.permissions)
        changed_fields.append("permissions")

    agent.updated_at = datetime.now(timezone.utc)
    db.flush()

    log_audit_event(
        db,
        event_type="agent_updated",
        category="agent",
        actor=actor,
        target=agent.id,
        description=f"Updated agent profile '{agent.id}' ({', '.join(changed_fields) or 'no changes'}).",
        outcome="success",
        evidence_ref=agent.id,
        details={"changed_fields": changed_fields},
    )
    return agent


def suspend_agent(db: Session, agent: Agent, reason: str, actor: str = "Human Operator") -> Agent:
    agent.status = "suspended"
    agent.updated_at = datetime.now(timezone.utc)
    db.flush()
    log_audit_event(
        db,
        event_type="agent_suspended",
        category="control",
        actor=actor,
        target=agent.id,
        description=f"Suspended agent '{agent.name}' ({agent.id}): {reason}",
        outcome="warning",
        evidence_ref=agent.id,
        details={"reason": reason},
    )
    return agent


def reactivate_agent(db: Session, agent: Agent, reason: str, actor: str = "Human Operator") -> Agent:
    agent.status = "active"
    if agent.identity_status == "revoked":
        agent.identity_status = "verified"
    agent.updated_at = datetime.now(timezone.utc)
    db.flush()
    log_audit_event(
        db,
        event_type="agent_reactivated",
        category="control",
        actor=actor,
        target=agent.id,
        description=f"Reactivated agent '{agent.name}' ({agent.id}): {reason}",
        outcome="success",
        evidence_ref=agent.id,
        details={"reason": reason},
    )
    return agent


def get_agent_history(db: Session, agent: Agent) -> Dict[str, Any]:
    rep_events = (
        db.query(ReputationEvent)
        .filter(ReputationEvent.agent_id == agent.id)
        .order_by(ReputationEvent.created_at.desc())
        .limit(50)
        .all()
    )
    assignments = (
        db.query(TaskAssignment)
        .filter(TaskAssignment.agent_id == agent.id)
        .order_by(TaskAssignment.started_at.desc())
        .limit(50)
        .all()
    )
    messages = (
        db.query(AgentMessage)
        .filter((AgentMessage.sender_id == agent.id) | (AgentMessage.recipient_id == agent.id))
        .order_by(AgentMessage.created_at.desc())
        .limit(50)
        .all()
    )
    sec_events = (
        db.query(SecurityEvent)
        .filter(
            (SecurityEvent.attacker_id == agent.id)
            | (SecurityEvent.target_agent_id == agent.id)
            | (SecurityEvent.claimed_id == agent.id)
        )
        .order_by(SecurityEvent.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "agent": serialize_agent(agent),
        "reputation_history": [
            {
                "id": e.id,
                "task_id": e.task_id,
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
        ],
        "assignments": [
            {
                "id": a.id,
                "task_id": a.task_id,
                "assigned_role": a.assigned_role,
                "match_score": a.match_score,
                "composite_score": a.composite_score,
                "status": a.status,
                "selection_reason": a.selection_reason,
                "started_at": a.started_at,
                "completed_at": a.completed_at,
            }
            for a in assignments
        ],
        "messages": [
            {
                "id": m.id,
                "task_id": m.task_id,
                "sender_id": m.sender_id,
                "claimed_sender_id": m.claimed_sender_id,
                "recipient_id": m.recipient_id,
                "message_type": m.message_type,
                "content": m.content,
                "verification_status": m.verification_status,
                "signature_verified": m.signature_verified,
                "rejection_reason": m.rejection_reason,
                "created_at": m.created_at,
            }
            for m in messages
        ],
        "security_events": [
            {
                "id": s.id,
                "attack_type": s.attack_type,
                "severity": s.severity,
                "detection_status": s.detection_status,
                "title": s.title,
                "reputation_impact": s.reputation_impact,
                "created_at": s.created_at,
            }
            for s in sec_events
        ],
    }
