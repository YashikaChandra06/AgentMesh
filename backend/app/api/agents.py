from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth import require_operator
from app.database import get_db
from app.models.agent import Agent
from app.schemas.agent import (
    AgentActionRequest,
    AgentCreate,
    AgentHistoryResponse,
    AgentResponse,
    AgentUpdate,
)
from app.services.agent_registry import (
    get_agent_history,
    reactivate_agent,
    register_agent,
    serialize_agent,
    suspend_agent,
    update_agent,
)

router = APIRouter(prefix="/api/agents", tags=["Agents"])


@router.get("", response_model=List[AgentResponse])
def list_agents(
    include_synthetic: bool = Query(default=False),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(Agent)
    if not include_synthetic:
        q = q.filter(Agent.is_synthetic.is_(False))
    if status_filter:
        q = q.filter(Agent.status == status_filter)
    agents = q.order_by(Agent.is_synthetic.asc(), Agent.created_at.asc()).all()
    return [serialize_agent(a) for a in agents]


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
def create_agent(
    payload: AgentCreate,
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    try:
        agent = register_agent(db, payload, actor=operator)
        db.commit()
        db.refresh(agent)
        return serialize_agent(agent)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    return serialize_agent(agent)


@router.put("/{agent_id}", response_model=AgentResponse)
def modify_agent(
    agent_id: str,
    payload: AgentUpdate,
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    update_agent(db, agent, payload, actor=operator)
    db.commit()
    db.refresh(agent)
    return serialize_agent(agent)


@router.post("/{agent_id}/suspend", response_model=AgentResponse)
def suspend(
    agent_id: str,
    payload: AgentActionRequest = AgentActionRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    suspend_agent(db, agent, payload.reason, actor=operator)
    db.commit()
    db.refresh(agent)
    return serialize_agent(agent)


@router.post("/{agent_id}/reactivate", response_model=AgentResponse)
def reactivate(
    agent_id: str,
    payload: AgentActionRequest = AgentActionRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    reactivate_agent(db, agent, payload.reason, actor=operator)
    db.commit()
    db.refresh(agent)
    return serialize_agent(agent)


@router.get("/{agent_id}/history", response_model=AgentHistoryResponse)
def agent_history(agent_id: str, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    return get_agent_history(db, agent)
