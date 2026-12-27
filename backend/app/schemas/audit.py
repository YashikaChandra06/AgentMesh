from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: str
    timestamp: datetime
    event_type: str
    category: str
    actor: str
    target: str
    description: str
    outcome: str
    related_task_id: Optional[str] = None
    evidence_ref: str
    details: Dict[str, Any]


class AuditListResponse(BaseModel):
    total: int
    items: List[AuditLogResponse]


class SettingsResponse(BaseModel):
    initial_reputation: float
    reward_verified_task: float
    reward_high_quality: float
    penalty_failed_task: float
    penalty_impersonation: float
    penalty_review_manipulation: float
    min_discovery_score: float
    require_verified_identity: bool
    environment_label: str
    gemini_configured: bool
    gemini_model: str
    updated_at: datetime


class SettingsUpdateRequest(BaseModel):
    initial_reputation: Optional[float] = None
    reward_verified_task: Optional[float] = None
    reward_high_quality: Optional[float] = None
    penalty_failed_task: Optional[float] = None
    penalty_impersonation: Optional[float] = None
    penalty_review_manipulation: Optional[float] = None
    min_discovery_score: Optional[float] = None
    require_verified_identity: Optional[bool] = None
