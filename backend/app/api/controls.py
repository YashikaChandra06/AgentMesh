from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth import require_operator
from app.config import get_settings
from app.database import get_db
from app.models.agent import Agent
from app.models.audit import AuditLog
from app.models.message import AgentMessage
from app.models.security import SecurityEvent
from app.models.task import Task
from app.schemas.audit import SettingsResponse, SettingsUpdateRequest
from app.services.agent_registry import serialize_agent
from app.services.attack_simulator import serialize_security_event
from app.services.audit_service import get_system_settings, log_audit_event, serialize_audit_log
from app.services.gemini_service import is_gemini_configured
from app.services.orchestrator import serialize_task_summary

router = APIRouter(tags=["Overview & Controls"])


@router.get("/api/overview")
def get_overview(db: Session = Depends(get_db)):
    core_agents = db.query(Agent).filter(Agent.is_synthetic.is_(False)).order_by(Agent.created_at.asc()).all()
    all_agents = db.query(Agent).order_by(Agent.is_synthetic.asc(), Agent.created_at.asc()).all()
    core_tasks = db.query(Task).filter(Task.is_synthetic.is_(False)).order_by(Task.created_at.desc()).all()

    registered_count = len(core_agents)
    active_count = sum(1 for a in core_agents if a.status == "active")
    completed_tasks = sum(1 for t in core_tasks if t.status in {"completed", "needs_human_review"})
    avg_trust = (
        round(sum(a.reputation_score for a in core_agents) / len(core_agents), 1)
        if core_agents
        else 0.0
    )
    security_incidents = db.query(SecurityEvent).count()
    blocked_incidents = (
        db.query(SecurityEvent).filter(SecurityEvent.detection_status == "blocked").count()
    )

    recent_sec = db.query(SecurityEvent).order_by(SecurityEvent.created_at.desc()).limit(6).all()
    recent_audit = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(12).all()
    recent_messages = db.query(AgentMessage).order_by(AgentMessage.created_at.desc()).limit(25).all()

    return {
        "metrics": {
            "registered_agents": registered_count,
            "active_agents": active_count,
            "tasks_completed": completed_tasks,
            "total_tasks": len(core_tasks),
            "network_trust_score": avg_trust,
            "security_incidents": security_incidents,
            "blocked_incidents": blocked_incidents,
            "synthetic_agents": len(all_agents) - registered_count,
        },
        "agents": [serialize_agent(a) for a in all_agents],
        "recent_tasks": [serialize_task_summary(db, t) for t in core_tasks[:6]],
        "security_activity": [serialize_security_event(s) for s in recent_sec],
        "recent_events": [serialize_audit_log(e) for e in recent_audit],
        "recent_messages": [
            {
                "id": m.id,
                "task_id": m.task_id,
                "sender_id": m.sender_id,
                "claimed_sender_id": m.claimed_sender_id,
                "recipient_id": m.recipient_id,
                "message_type": m.message_type,
                "content": m.content,
                "signature_verified": m.signature_verified,
                "verification_status": m.verification_status,
                "created_at": m.created_at,
            }
            for m in recent_messages
        ],
        "environment": get_settings().environment,
        "gemini_configured": is_gemini_configured(),
    }


@router.get("/api/settings", response_model=SettingsResponse)
def read_settings(db: Session = Depends(get_db)):
    row = get_system_settings(db)
    cfg = get_settings()
    return {
        "initial_reputation": row.initial_reputation,
        "reward_verified_task": row.reward_verified_task,
        "reward_high_quality": row.reward_high_quality,
        "penalty_failed_task": row.penalty_failed_task,
        "penalty_impersonation": row.penalty_impersonation,
        "penalty_review_manipulation": row.penalty_review_manipulation,
        "min_discovery_score": row.min_discovery_score,
        "require_verified_identity": bool(row.require_verified_identity),
        "environment_label": row.environment_label,
        "gemini_configured": is_gemini_configured(),
        "gemini_model": cfg.gemini_model,
        "updated_at": row.updated_at,
    }


@router.put("/api/settings", response_model=SettingsResponse)
def update_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    row = get_system_settings(db)
    changed = []
    for field in (
        "initial_reputation",
        "reward_verified_task",
        "reward_high_quality",
        "penalty_failed_task",
        "penalty_impersonation",
        "penalty_review_manipulation",
        "min_discovery_score",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(row, field, float(val))
            changed.append(f"{field}={val}")
    if payload.require_verified_identity is not None:
        row.require_verified_identity = 1 if payload.require_verified_identity else 0
        changed.append(f"require_verified_identity={payload.require_verified_identity}")

    log_audit_event(
        db,
        event_type="settings_updated",
        category="control",
        actor=operator,
        target="SYSTEM-SETTINGS",
        description=f"Updated trust & discovery configuration: {', '.join(changed) or 'no changes'}.",
        outcome="success",
        evidence_ref="SYSTEM-SETTINGS",
    )
    db.commit()
    db.refresh(row)
    cfg = get_settings()
    return {
        "initial_reputation": row.initial_reputation,
        "reward_verified_task": row.reward_verified_task,
        "reward_high_quality": row.reward_high_quality,
        "penalty_failed_task": row.penalty_failed_task,
        "penalty_impersonation": row.penalty_impersonation,
        "penalty_review_manipulation": row.penalty_review_manipulation,
        "min_discovery_score": row.min_discovery_score,
        "require_verified_identity": bool(row.require_verified_identity),
        "environment_label": row.environment_label,
        "gemini_configured": is_gemini_configured(),
        "gemini_model": cfg.gemini_model,
        "updated_at": row.updated_at,
    }
