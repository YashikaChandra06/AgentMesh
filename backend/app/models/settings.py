from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SystemSettings(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    initial_reputation: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)
    reward_verified_task: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    reward_high_quality: Mapped[float] = mapped_column(Float, nullable=False, default=3.0)
    penalty_failed_task: Mapped[float] = mapped_column(Float, nullable=False, default=-8.0)
    penalty_impersonation: Mapped[float] = mapped_column(Float, nullable=False, default=-25.0)
    penalty_review_manipulation: Mapped[float] = mapped_column(Float, nullable=False, default=-15.0)
    min_discovery_score: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    require_verified_identity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    environment_label: Mapped[str] = mapped_column(String(64), nullable=False, default="DEMO / LOCAL")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
