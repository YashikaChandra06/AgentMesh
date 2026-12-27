from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.schemas.audit import AuditListResponse, AuditLogResponse
from app.services.audit_service import serialize_audit_log

router = APIRouter(prefix="/api/audit", tags=["Audit"])


def _filtered_query(
    db: Session,
    *,
    search: Optional[str] = None,
    category: Optional[str] = None,
    event_type: Optional[str] = None,
    agent_id: Optional[str] = None,
    outcome: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    q = db.query(AuditLog)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                AuditLog.id.ilike(term),
                AuditLog.description.ilike(term),
                AuditLog.actor.ilike(term),
                AuditLog.target.ilike(term),
                AuditLog.related_task_id.ilike(term),
                AuditLog.event_type.ilike(term),
            )
        )
    if category:
        q = q.filter(AuditLog.category == category)
    if event_type:
        q = q.filter(AuditLog.event_type == event_type)
    if agent_id:
        q = q.filter(or_(AuditLog.actor == agent_id, AuditLog.target == agent_id))
    if outcome:
        q = q.filter(AuditLog.outcome == outcome)
    if start_date:
        try:
            dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
            q = q.filter(AuditLog.timestamp >= dt)
        except ValueError:
            pass
    if end_date:
        try:
            dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
            q = q.filter(AuditLog.timestamp <= dt)
        except ValueError:
            pass
    return q


@router.get("/export")
def export_audit_csv(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    agent_id: Optional[str] = Query(default=None),
    outcome: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = _filtered_query(
        db,
        search=search,
        category=category,
        event_type=event_type,
        agent_id=agent_id,
        outcome=outcome,
        start_date=start_date,
        end_date=end_date,
    )
    rows = q.order_by(AuditLog.timestamp.desc()).limit(2000).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Event ID",
            "Timestamp",
            "Category",
            "Event Type",
            "Actor",
            "Target",
            "Outcome",
            "Related Task ID",
            "Evidence Ref",
            "Description",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.id,
                r.timestamp.isoformat(),
                r.category,
                r.event_type,
                r.actor,
                r.target,
                r.outcome,
                r.related_task_id or "",
                r.evidence_ref,
                r.description,
            ]
        )

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="agentmesh-audit-logs.csv"'},
    )


@router.get("", response_model=AuditListResponse)
def list_audit_logs(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    agent_id: Optional[str] = Query(default=None),
    outcome: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    q = _filtered_query(
        db,
        search=search,
        category=category,
        event_type=event_type,
        agent_id=agent_id,
        outcome=outcome,
        start_date=start_date,
        end_date=end_date,
    )
    total = q.count()
    items = q.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
    return {"total": total, "items": [serialize_audit_log(i) for i in items]}


@router.get("/{event_id}", response_model=AuditLogResponse)
def get_audit_log(event_id: str, db: Session = Depends(get_db)):
    entry = db.query(AuditLog).filter(AuditLog.id == event_id).first()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Audit event '{event_id}' not found.")
    return serialize_audit_log(entry)
