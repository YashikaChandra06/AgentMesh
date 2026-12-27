from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field


class ReviewCreateRequest(BaseModel):
    task_id: str
    reviewer_id: str
    target_agent_id: str
    rating: float = Field(..., ge=1.0, le=5.0)
    comment: str = Field(default="", max_length=1000)


class ReputationEventResponse(BaseModel):
    id: str
    agent_id: str
    agent_name: Optional[str] = None
    task_id: Optional[str] = None
    event_type: str
    previous_score: float
    delta: float
    new_score: float
    reason: str
    evidence_ref: str
    verification_status: str
    created_at: datetime


class ReputationRankingItem(BaseModel):
    rank: int
    agent_id: str
    name: str
    role: str
    status: str
    identity_status: str
    is_synthetic: bool
    reputation_score: float
    previous_score: float
    net_change: float
    completed_tasks: int
    failed_tasks: int
    success_rate: float
    total_events: int
    accepted_reviews: int
    rejected_reviews: int


class ReputationOverviewResponse(BaseModel):
    rankings: List[ReputationRankingItem]
    recent_events: List[ReputationEventResponse]
    recent_reviews: List[dict[str, Any]]
    config: dict[str, Any]
