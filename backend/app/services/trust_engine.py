from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.reputation import ReputationEvent, ReviewRecord
from app.models.task import TaskAssignment
from app.services.audit_service import generate_id, get_system_settings, log_audit_event
from app.utils.validators import clamp_score


def apply_reputation_event(
    db: Session,
    *,
    agent_id: str,
    event_type: str,
    delta: float,
    reason: str,
    evidence_ref: str,
    task_id: Optional[str] = None,
    verification_status: str = "verified",
    attributed: bool = True,
) -> Optional[ReputationEvent]:
    """
    Apply a reputation update ONLY when attribution/verification is confirmed.
    Unverified allegations never reduce an agent's score automatically.
    """
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent is None:
        return None

    previous = round(agent.reputation_score, 2)

    if verification_status != "verified" or not attributed:
        event = ReputationEvent(
            id=generate_id("REP"),
            agent_id=agent_id,
            task_id=task_id,
            event_type=event_type,
            previous_score=previous,
            delta=0.0,
            new_score=previous,
            reason=f"[PENDING/UNVERIFIED — no score applied] {reason}",
            evidence_ref=evidence_ref,
            verification_status="pending" if not attributed else verification_status,
            created_at=datetime.now(timezone.utc),
        )
        db.add(event)
        db.flush()
        return event

    new_score = clamp_score(previous + delta, 0.0, 100.0)
    actual_delta = round(new_score - previous, 2)
    agent.reputation_score = new_score
    agent.updated_at = datetime.now(timezone.utc)

    event = ReputationEvent(
        id=generate_id("REP"),
        agent_id=agent_id,
        task_id=task_id,
        event_type=event_type,
        previous_score=previous,
        delta=actual_delta,
        new_score=new_score,
        reason=reason,
        evidence_ref=evidence_ref,
        verification_status="verified",
        created_at=datetime.now(timezone.utc),
    )
    db.add(event)
    db.flush()

    log_audit_event(
        db,
        event_type="reputation_updated",
        category="reputation",
        actor="TRUST-ENGINE",
        target=agent_id,
        description=f"Reputation adjusted {actual_delta:+.1f} ({previous:.1f} → {new_score:.1f}): {reason}",
        outcome="success" if actual_delta >= 0 else "warning",
        related_task_id=task_id,
        evidence_ref=event.id,
        details={
            "event_type": event_type,
            "previous_score": previous,
            "delta": actual_delta,
            "new_score": new_score,
            "evidence_ref": evidence_ref,
        },
    )
    return event


def submit_review(
    db: Session,
    *,
    task_id: str,
    reviewer_id: str,
    target_agent_id: str,
    rating: float,
    comment: str = "",
    provenance_fingerprint: str = "",
    burst_window_seconds: int = 120,
    allow_reputation_effect: bool = True,
) -> Tuple[ReviewRecord, bool, List[str]]:
    """
    Validate review eligibility and detect manipulation patterns.

    Defenses enforced:
    1. Blocks self-reviews (reviewer_id == target_agent_id).
    2. Requires reviewer to be registered and non-revoked.
    3. Requires reviewer to be an eligible participant assigned to the task.
    4. Blocks duplicate reviews for the same (task_id, reviewer_id, target_agent_id).
    5. Detects suspicious Sybil-like clusters sharing origin_cluster / provenance_fingerprint
       or burst timing patterns giving extreme ratings.

    NOTE: Simple duplicate checking and cluster heuristics do NOT completely prevent
    sophisticated Sybil attacks with distinct identities and isolated infrastructure.
    """
    flags: List[str] = []
    reviewer = db.query(Agent).filter(Agent.id == reviewer_id).first()
    target = db.query(Agent).filter(Agent.id == target_agent_id).first()

    if target is None:
        flags.append(f"Target agent '{target_agent_id}' does not exist.")
    if reviewer is None:
        flags.append(f"Reviewer agent '{reviewer_id}' is not registered.")
    elif reviewer.identity_status == "revoked":
        flags.append(f"Reviewer '{reviewer_id}' identity is revoked.")

    if reviewer_id == target_agent_id:
        flags.append("Self-review blocked: an agent cannot rate itself.")

    # Check task participation eligibility
    assignment = (
        db.query(TaskAssignment)
        .filter(TaskAssignment.task_id == task_id, TaskAssignment.agent_id == reviewer_id)
        .first()
    )
    if assignment is None:
        flags.append(
            f"Ineligible reviewer: '{reviewer_id}' was not assigned as a participant on task '{task_id}'."
        )

    # Duplicate review prevention
    existing = (
        db.query(ReviewRecord)
        .filter(
            ReviewRecord.task_id == task_id,
            ReviewRecord.reviewer_id == reviewer_id,
            ReviewRecord.target_agent_id == target_agent_id,
        )
        .first()
    )
    if existing is not None:
        flags.append(
            f"Duplicate review blocked: '{reviewer_id}' has already reviewed '{target_agent_id}' for task '{task_id}'."
        )

    # Provenance & suspicious cluster / burst detection
    suspicious = False
    effective_provenance = provenance_fingerprint or (
        reviewer.origin_cluster if reviewer and reviewer.origin_cluster else ""
    )
    if effective_provenance:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=burst_window_seconds)
        same_cluster_count = (
            db.query(ReviewRecord)
            .filter(
                ReviewRecord.target_agent_id == target_agent_id,
                ReviewRecord.provenance_fingerprint == effective_provenance,
                ReviewRecord.created_at >= cutoff,
            )
            .count()
        )
        if same_cluster_count >= 1:
            suspicious = True
            flags.append(
                f"Suspicious coordinated review cluster detected: provenance fingerprint '{effective_provenance}' "
                f"submitted multiple ratings for '{target_agent_id}' within {burst_window_seconds}s."
            )

    accepted = len(flags) == 0
    rejection_reason = "; ".join(flags) if flags else None

    record = ReviewRecord(
        id=generate_id("REV"),
        task_id=task_id,
        reviewer_id=reviewer_id,
        target_agent_id=target_agent_id,
        rating=round(max(1.0, min(5.0, float(rating))), 2),
        comment=comment[:1000],
        provenance_fingerprint=effective_provenance[:64],
        accepted=accepted,
        suspicious=suspicious or (reviewer_id == target_agent_id) or (existing is not None),
        rejection_reason=rejection_reason,
        created_at=datetime.now(timezone.utc),
    )
    db.add(record)
    db.flush()

    if accepted and allow_reputation_effect and rating >= 4.0:
        cfg = get_system_settings(db)
        apply_reputation_event(
            db,
            agent_id=target_agent_id,
            event_type="high_quality",
            delta=min(cfg.reward_high_quality, 3.0),
            reason=f"Verified peer review ({rating:.1f}/5) from eligible participant {reviewer_id}.",
            evidence_ref=record.id,
            task_id=task_id,
            verification_status="verified",
        )
    elif not accepted:
        log_audit_event(
            db,
            event_type="review_rejected",
            category="reputation",
            actor=reviewer_id,
            target=target_agent_id,
            description=rejection_reason or "Review rejected by trust policy.",
            outcome="blocked",
            related_task_id=task_id,
            evidence_ref=record.id,
            details={"rating": rating, "flags": flags, "provenance": effective_provenance},
        )

    return record, accepted, flags


def get_reputation_overview(db: Session) -> Dict[str, Any]:
    agents = db.query(Agent).order_by(Agent.reputation_score.desc(), Agent.name.asc()).all()
    cfg = get_system_settings(db)
    agent_names = {a.id: a.name for a in agents}

    rankings = []
    for idx, agent in enumerate(agents, start=1):
        events = (
            db.query(ReputationEvent)
            .filter(ReputationEvent.agent_id == agent.id)
            .order_by(ReputationEvent.created_at.desc())
            .all()
        )
        previous_score = events[0].previous_score if events else agent.reputation_score
        net_change = round(agent.reputation_score - cfg.initial_reputation, 2)
        total_tasks = agent.completed_tasks + agent.failed_tasks
        success_rate = round((agent.completed_tasks / total_tasks) * 100, 1) if total_tasks > 0 else 100.0
        accepted_reviews = (
            db.query(ReviewRecord)
            .filter(ReviewRecord.target_agent_id == agent.id, ReviewRecord.accepted.is_(True))
            .count()
        )
        rejected_reviews = (
            db.query(ReviewRecord)
            .filter(ReviewRecord.target_agent_id == agent.id, ReviewRecord.accepted.is_(False))
            .count()
        )
        rankings.append(
            {
                "rank": idx,
                "agent_id": agent.id,
                "name": agent.name,
                "role": agent.role,
                "status": agent.status,
                "identity_status": agent.identity_status,
                "is_synthetic": agent.is_synthetic,
                "reputation_score": round(agent.reputation_score, 2),
                "previous_score": round(previous_score, 2),
                "net_change": net_change,
                "completed_tasks": agent.completed_tasks,
                "failed_tasks": agent.failed_tasks,
                "success_rate": success_rate,
                "total_events": len(events),
                "accepted_reviews": accepted_reviews,
                "rejected_reviews": rejected_reviews,
            }
        )

    recent_events = (
        db.query(ReputationEvent).order_by(ReputationEvent.created_at.desc()).limit(50).all()
    )
    recent_reviews = db.query(ReviewRecord).order_by(ReviewRecord.created_at.desc()).limit(50).all()

    return {
        "rankings": rankings,
        "recent_events": [
            {
                "id": e.id,
                "agent_id": e.agent_id,
                "agent_name": agent_names.get(e.agent_id, e.agent_id),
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
            for e in recent_events
        ],
        "recent_reviews": [
            {
                "id": r.id,
                "task_id": r.task_id,
                "reviewer_id": r.reviewer_id,
                "target_agent_id": r.target_agent_id,
                "rating": r.rating,
                "comment": r.comment,
                "provenance_fingerprint": r.provenance_fingerprint,
                "accepted": r.accepted,
                "suspicious": r.suspicious,
                "rejection_reason": r.rejection_reason,
                "created_at": r.created_at,
            }
            for r in recent_reviews
        ],
        "config": {
            "initial_reputation": cfg.initial_reputation,
            "reward_verified_task": cfg.reward_verified_task,
            "reward_high_quality": cfg.reward_high_quality,
            "penalty_failed_task": cfg.penalty_failed_task,
            "penalty_impersonation": cfg.penalty_impersonation,
            "penalty_review_manipulation": cfg.penalty_review_manipulation,
        },
    }
