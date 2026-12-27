from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(120), nullable=False, default="Autonomous Agent")
    owner: Mapped[str] = mapped_column(String(120), nullable=False, default="Unknown Owner")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    responsibilities_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    capabilities_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    permissions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    # Identity & security — signing_secret is NEVER serialized to API responses
    signing_secret: Mapped[str] = mapped_column(String(128), nullable=False)
    public_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    identity_status: Mapped[str] = mapped_column(String(32), nullable=False, default="verified")
    # verified | pending | revoked
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    # active | suspended | malicious
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    origin_cluster: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)

    # Reputation & performance stats
    reputation_score: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)
    completed_tasks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_tasks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_verifications_passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
