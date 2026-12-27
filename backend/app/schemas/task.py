from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=10, max_length=6000)
    required_capabilities: List[str] = Field(default_factory=list)
    priority: str = Field(default="high", pattern="^(low|medium|high|critical)$")
    constraints: str = Field(default="", max_length=2000)
    expected_output: str = Field(default="", max_length=2000)
    evidence_payload: Dict[str, Any] = Field(default_factory=dict)
    created_by: str = Field(default="Human Operator", max_length=120)
    auto_discover: bool = Field(default=True)


class TaskExecuteRequest(BaseModel):
    max_steps: Optional[int] = Field(default=None, ge=1, le=8)
    pause_after_current_step: bool = Field(default=False)


class HumanControlRequest(BaseModel):
    reason: str = Field(default="", max_length=1000)
    reviewer: str = Field(default="Human Operator", max_length=120)


class DiscoveryMatchRequest(BaseModel):
    task_id: Optional[str] = None
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=6000)
    required_capabilities: List[str] = Field(default_factory=list)
    constraints: str = Field(default="", max_length=2000)
    expected_output: str = Field(default="", max_length=2000)
    include_synthetic: bool = Field(default=False)


class DiscoveryMatchResponse(BaseModel):
    id: str
    task_id: Optional[str] = None
    required_capabilities: List[str]
    matched_agents: List[Dict[str, Any]]
    rejected_agents: List[Dict[str, Any]]
    algorithm_notes: str
    created_at: datetime


class TaskSummaryResponse(BaseModel):
    id: str
    title: str
    description: str
    required_capabilities: List[str]
    extracted_capabilities: List[str]
    priority: str
    constraints: str
    expected_output: str
    status: str
    current_step: int
    total_steps: int
    step_states: List[Dict[str, Any]]
    final_decision: Optional[str] = None
    final_summary: Optional[str] = None
    human_approval_status: str
    human_reviewer: Optional[str] = None
    human_notes: Optional[str] = None
    assigned_agents: List[Dict[str, Any]]
    is_synthetic: bool
    created_by: str
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    updated_at: datetime


class TaskDetailResponse(TaskSummaryResponse):
    evidence_payload: Dict[str, Any]
    discovery_result: Optional[Dict[str, Any]] = None
    contributions: List[Dict[str, Any]]
    verifications: List[Dict[str, Any]]
    messages: List[Dict[str, Any]]
    reputation_events: List[Dict[str, Any]]
