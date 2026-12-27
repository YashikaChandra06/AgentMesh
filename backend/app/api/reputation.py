from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth import require_operator
from app.database import get_db
from app.models.agent import Agent
from app.models.reputation import ReputationEvent
from app.schemas.reputation import (
    ReputationEventResponse,
    ReputationOverviewResponse,
    ReviewCreateRequest,
)
from app.services.trust_engine import get_reputation_overview, submit_review

router = APIRouter(prefix="/api/reputation", tags=["Reputation"])


@router.get("", response_model=ReputationOverviewResponse)
def reputation_overview(db: Session = Depends(get_db)):
    return get_reputation_overview(db)


@router.get("/{agent_id}")
def get_agent_reputation(agent_id: str, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    events = (
        db.query(ReputationEvent)
        .filter(ReputationEvent.agent_id == agent_id)
        .order_by(ReputationEvent.created_at.desc())
        .all()
    )
    previous = events[0].previous_score if events else agent.reputation_score
    return {
        "agent_id": agent.id,
        "name": agent.name,
        "role": agent.role,
        "reputation_score": round(agent.reputation_score, 2),
        "previous_score": round(previous, 2),
        "total_events": len(events),
        "completed_tasks": agent.completed_tasks,
        "failed_tasks": agent.failed_tasks,
    }


@router.get("/{agent_id}/history", response_model=List[ReputationEventResponse])
def get_agent_reputation_history(agent_id: str, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    events = (
        db.query(ReputationEvent)
        .filter(ReputationEvent.agent_id == agent_id)
        .order_by(ReputationEvent.created_at.desc())
        .all()
    )
    return [
        {
            "id": e.id,
            "agent_id": e.agent_id,
            "agent_name": agent.name,
            "task_id": e.task_id,
            "event_type": e.event_type,
            "previous_score": e.previous_score,
            "delta": e.delta,
            "new_score": e.new_score,
            "reason": e.reason,
            "evidence_ref": e.evidence_ref,
            "verification_status": e.verification_status,
            "created_at": e.created_at,
        }
        for e in events
    ]


@router.post("/reviews")
def create_review(
    payload: ReviewCreateRequest,
    db: Session = Depends(get_db),
    _operator: str = Depends(require_operator),
):
    record, accepted, flags = submit_review(
        db,
        task_id=payload.task_id,
        reviewer_id=payload.reviewer_id,
        target_agent_id=payload.target_agent_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.commit()
    return {
        "id": record.id,
        "accepted": accepted,
        "suspicious": record.suspicious,
        "flags": flags,
        "rejection_reason": record.rejection_reason,
    }
