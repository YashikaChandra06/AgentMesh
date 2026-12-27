from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    attack_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # impersonation | fake_reviews | bad_work | unauthorized_access
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="high")
    # low | medium | high | critical
    detection_status: Mapped[str] = mapped_column(String(32), nullable=False, default="detected")
    # detected | blocked | mitigated | unresolved
    attacker_id: Mapped[str] = mapped_column(String(64), nullable=False)
    claimed_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_agent_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    task_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    defense_action: Mapped[str] = mapped_column(Text, nullable=False)
    reputation_impact: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    attributed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    audit_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
