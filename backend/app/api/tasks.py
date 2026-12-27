from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth import require_operator
from app.database import get_db
from app.models.task import Task
from app.schemas.task import (
    HumanControlRequest,
    TaskCreate,
    TaskDetailResponse,
    TaskExecuteRequest,
    TaskSummaryResponse,
)
from app.services.orchestrator import (
    approve_task,
    cancel_task,
    create_task,
    execute_task,
    pause_task,
    reject_task,
    resume_task,
    serialize_task_detail,
    serialize_task_summary,
)

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def _get_task_or_404(db: Session, task_id: str) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task '{task_id}' not found.")
    return task


@router.get("", response_model=List[TaskSummaryResponse])
def list_tasks(
    include_synthetic: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(Task)
    if not include_synthetic:
        q = q.filter(Task.is_synthetic.is_(False))
    tasks = q.order_by(Task.created_at.desc()).all()
    return [serialize_task_summary(db, t) for t in tasks]


@router.post("", response_model=TaskDetailResponse, status_code=status.HTTP_201_CREATED)
def submit_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    if not payload.created_by:
        payload.created_by = operator
    task = create_task(db, payload)
    db.commit()
    db.refresh(task)
    return serialize_task_detail(db, task)


@router.get("/{task_id}", response_model=TaskDetailResponse)
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = _get_task_or_404(db, task_id)
    return serialize_task_detail(db, task)


@router.post("/{task_id}/execute", response_model=TaskDetailResponse)
def run_task(
    task_id: str,
    payload: TaskExecuteRequest = TaskExecuteRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    task = _get_task_or_404(db, task_id)
    try:
        execute_task(db, task, max_steps=payload.max_steps, actor=operator)
        db.commit()
        db.refresh(task)
        return serialize_task_detail(db, task)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/{task_id}/approve", response_model=TaskDetailResponse)
def approve(
    task_id: str,
    payload: HumanControlRequest = HumanControlRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    task = _get_task_or_404(db, task_id)
    approve_task(db, task, payload.reviewer or operator, payload.reason)
    db.commit()
    db.refresh(task)
    return serialize_task_detail(db, task)


@router.post("/{task_id}/reject", response_model=TaskDetailResponse)
def reject(
    task_id: str,
    payload: HumanControlRequest = HumanControlRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    task = _get_task_or_404(db, task_id)
    reject_task(db, task, payload.reviewer or operator, payload.reason)
    db.commit()
    db.refresh(task)
    return serialize_task_detail(db, task)


@router.post("/{task_id}/pause", response_model=TaskDetailResponse)
def pause(
    task_id: str,
    payload: HumanControlRequest = HumanControlRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    task = _get_task_or_404(db, task_id)
    try:
        pause_task(db, task, payload.reason, actor=operator)
        db.commit()
        db.refresh(task)
        return serialize_task_detail(db, task)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/{task_id}/resume", response_model=TaskDetailResponse)
def resume(
    task_id: str,
    payload: HumanControlRequest = HumanControlRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    task = _get_task_or_404(db, task_id)
    try:
        resume_task(db, task, payload.reason, actor=operator)
        db.commit()
        db.refresh(task)
        return serialize_task_detail(db, task)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/{task_id}/cancel", response_model=TaskDetailResponse)
def cancel(
    task_id: str,
    payload: HumanControlRequest = HumanControlRequest(),
    db: Session = Depends(get_db),
    operator: str = Depends(require_operator),
):
    task = _get_task_or_404(db, task_id)
    cancel_task(db, task, payload.reason, actor=operator)
    db.commit()
    db.refresh(task)
    return serialize_task_detail(db, task)
