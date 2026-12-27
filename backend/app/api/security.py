from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.auth import require_operator
from app.database import get_db
from app.models.security import SecurityEvent
from app.schemas.security import (
    AttackResultResponse,
    AttackTriggerRequest,
    RunAllAttacksResponse,
    SecurityEventResponse,
)
from app.services.attack_simulator import (
    run_all_attacks,
    run_bad_work_attack,
    run_fake_reviews_attack,
    run_impersonation_attack,
    serialize_security_event,
)

router = APIRouter(prefix="/api/security", tags=["Security"])


@router.post("/attacks/impersonation", response_model=AttackResultResponse)
def trigger_impersonation(
    payload: AttackTriggerRequest = AttackTriggerRequest(),
    db: Session = Depends(get_db),
    _operator: str = Depends(require_operator),
):
    result = run_impersonation_attack(
        db,
        attacker_id=payload.attacker_id,
        target_agent_id=payload.target_agent_id,
    )
    db.commit()
    return result


@router.post("/attacks/fake-reviews", response_model=AttackResultResponse)
def trigger_fake_reviews(
    payload: AttackTriggerRequest = AttackTriggerRequest(),
    db: Session = Depends(get_db),
    _operator: str = Depends(require_operator),
):
    result = run_fake_reviews_attack(
        db,
        attacker_id=payload.attacker_id,
        target_agent_id=payload.target_agent_id,
    )
    db.commit()
    return result


@router.post("/attacks/bad-work", response_model=AttackResultResponse)
def trigger_bad_work(
    payload: AttackTriggerRequest = AttackTriggerRequest(),
    db: Session = Depends(get_db),
    _operator: str = Depends(require_operator),
):
    result = run_bad_work_attack(
        db,
        attacker_id=payload.attacker_id,
        target_agent_id=payload.target_agent_id,
    )
    db.commit()
    return result


@router.post("/attacks/run-all", response_model=RunAllAttacksResponse)
def trigger_all_attacks(
    db: Session = Depends(get_db),
    _operator: str = Depends(require_operator),
):
    result = run_all_attacks(db)
    db.commit()
    return result


@router.get("/events", response_model=List[SecurityEventResponse])
def list_security_events(
    attack_type: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(SecurityEvent)
    if attack_type:
        q = q.filter(SecurityEvent.attack_type == attack_type)
    events = q.order_by(SecurityEvent.created_at.desc()).limit(limit).all()
    return [serialize_security_event(e) for e in events]
