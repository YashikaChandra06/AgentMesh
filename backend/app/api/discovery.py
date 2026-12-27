from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.task import DiscoveryResult
from app.schemas.task import DiscoveryMatchRequest, DiscoveryMatchResponse
from app.services.discovery_engine import match_agents_for_task
from app.utils.validators import safe_json_loads

router = APIRouter(prefix="/api/discovery", tags=["Discovery"])


@router.post("/match", response_model=DiscoveryMatchResponse)
def discover_agents(payload: DiscoveryMatchRequest, db: Session = Depends(get_db)):
    result = match_agents_for_task(
        db,
        task_id=payload.task_id,
        title=payload.title,
        description=payload.description,
        required_capabilities=payload.required_capabilities,
        constraints=payload.constraints,
        expected_output=payload.expected_output,
        include_synthetic=payload.include_synthetic,
        persist=bool(payload.task_id),
    )
    if payload.task_id:
        db.commit()
    return result


@router.get("/results/{task_id}", response_model=DiscoveryMatchResponse)
def get_discovery_results(task_id: str, db: Session = Depends(get_db)):
    dr = (
        db.query(DiscoveryResult)
        .filter(DiscoveryResult.task_id == task_id)
        .order_by(DiscoveryResult.created_at.desc())
        .first()
    )
    if dr is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No discovery results found for task '{task_id}'.",
        )
    return {
        "id": dr.id,
        "task_id": dr.task_id,
        "required_capabilities": safe_json_loads(dr.required_capabilities_json, []),
        "matched_agents": safe_json_loads(dr.matched_agents_json, []),
        "rejected_agents": safe_json_loads(dr.rejected_agents_json, []),
        "algorithm_notes": dr.algorithm_notes,
        "created_at": dr.created_at,
    }
