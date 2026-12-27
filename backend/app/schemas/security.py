from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AttackTriggerRequest(BaseModel):
    attacker_id: Optional[str] = Field(default=None, max_length=64)
    target_agent_id: Optional[str] = Field(default=None, max_length=64)
    notes: str = Field(default="", max_length=500)


class SecurityEventResponse(BaseModel):
    id: str
    attack_type: str
    severity: str
    detection_status: str
    attacker_id: str
    claimed_id: Optional[str] = None
    target_agent_id: Optional[str] = None
    task_id: Optional[str] = None
    title: str
    description: str
    defense_action: str
    reputation_impact: float
    attributed: bool
    evidence: Dict[str, Any]
    audit_event_id: Optional[str] = None
    created_at: datetime


class AttackResultResponse(BaseModel):
    attack_type: str
    title: str
    blocked: bool
    detection_status: str
    attacker_id: str
    claimed_id: Optional[str] = None
    target_agent_id: Optional[str] = None
    task_id: Optional[str] = None
    reputation_impact: float
    defense_summary: str
    details: Dict[str, Any]
    security_event: SecurityEventResponse
    audit_event_id: str


class RunAllAttacksResponse(BaseModel):
    executed_at: datetime
    total_attacks: int
    blocked_count: int
    all_defended: bool
    results: List[AttackResultResponse]
    summary: str
