from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.settings import SystemSettings
from app.utils.validators import safe_json_dumps, safe_json_loads


def generate_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def get_system_settings(db: Session) -> SystemSettings:
    row = db.query(SystemSettings).filter(SystemSettings.id == 1).first()
    if row is None:
        from app.config import get_settings

        cfg = get_settings()
        row = SystemSettings(
            id=1,
            initial_reputation=cfg.initial_reputation,
            reward_verified_task=cfg.reward_verified_task,
            reward_high_quality=cfg.reward_high_quality,
            penalty_failed_task=cfg.penalty_failed_task,
            penalty_impersonation=cfg.penalty_impersonation,
            penalty_review_manipulation=cfg.penalty_review_manipulation,
            min_discovery_score=20.0,
            require_verified_identity=1,
            environment_label=cfg.environment,
        )
        db.add(row)
        db.flush()
    return row


def log_audit_event(
    db: Session,
    *,
    event_type: str,
    category: str,
    actor: str,
    description: str,
    outcome: str = "success",
    target: str = "",
    related_task_id: Optional[str] = None,
    evidence_ref: str = "",
    details: Optional[dict[str, Any]] = None,
) -> AuditLog:
    entry = AuditLog(
        id=generate_id("EVT"),
        timestamp=datetime.now(timezone.utc),
        event_type=event_type,
        category=category,
        actor=actor,
        target=target,
        description=description[:512],
        outcome=outcome,
        related_task_id=related_task_id,
        evidence_ref=evidence_ref[:128],
        details_json=safe_json_dumps(details or {})[:4000],
    )
    db.add(entry)
    db.flush()
    return entry


def serialize_audit_log(entry: AuditLog) -> dict[str, Any]:
    return {
        "id": entry.id,
        "timestamp": entry.timestamp,
        "event_type": entry.event_type,
        "category": entry.category,
        "actor": entry.actor,
        "target": entry.target,
        "description": entry.description,
        "outcome": entry.outcome,
        "related_task_id": entry.related_task_id,
        "evidence_ref": entry.evidence_ref,
        "details": safe_json_loads(entry.details_json, {}),
    }
