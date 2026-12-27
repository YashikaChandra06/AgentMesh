from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    id: Optional[str] = Field(default=None, max_length=64)
    name: str = Field(..., min_length=2, max_length=120)
    role: str = Field(default="Autonomous Agent", max_length=120)
    owner: str = Field(..., min_length=2, max_length=120)
    description: str = Field(default="", max_length=2000)
    responsibilities: List[str] = Field(default_factory=list)
    capabilities: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)
    identity_status: str = Field(default="verified", pattern="^(verified|pending|revoked)$")


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[str] = Field(default=None, max_length=120)
    owner: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    responsibilities: Optional[List[str]] = None
    capabilities: Optional[List[str]] = None
    permissions: Optional[List[str]] = None


class AgentActionRequest(BaseModel):
    reason: str = Field(default="Action initiated by human operator", max_length=500)


class AgentResponse(BaseModel):
    id: str
    name: str
    role: str
    owner: str
    description: str
    responsibilities: List[str]
    capabilities: List[str]
    permissions: List[str]
    public_fingerprint: str
    identity_status: str
    status: str
    is_synthetic: bool
    reputation_score: float
    completed_tasks: int
    failed_tasks: int
    success_rate: float
    total_verifications_passed: int
    created_at: datetime
    updated_at: datetime
    last_active_at: Optional[datetime] = None


class AgentHistoryResponse(BaseModel):
    agent: AgentResponse
    reputation_history: List[dict[str, Any]]
    assignments: List[dict[str, Any]]
    messages: List[dict[str, Any]]
    security_events: List[dict[str, Any]]
