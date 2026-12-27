from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.message import AgentMessage
from app.services.audit_service import generate_id, log_audit_event
from app.utils.signatures import (
    compute_payload_hash,
    compute_public_fingerprint,
    generate_signing_secret,
    sign_payload,
    verify_payload_signature,
)
from app.utils.validators import safe_json_dumps

COORDINATOR_ID = "ORCHESTRATOR-CORE"
COORDINATOR_SECRET_SALT = "agentmesh-coordinator-runtime-identity"


def issue_agent_identity(agent_id: str) -> Tuple[str, str]:
    """Return (signing_secret, public_fingerprint) for a newly registered agent."""
    secret = generate_signing_secret()
    fingerprint = compute_public_fingerprint(agent_id, secret)
    return secret, fingerprint


def sign_agent_message(
    db: Session,
    *,
    sender_agent: Agent,
    recipient_id: str,
    payload: dict[str, Any],
    override_secret: Optional[str] = None,
    claimed_sender_id: Optional[str] = None,
) -> Tuple[str, str]:
    """Sign a message payload with the sender's secret (or an attacker override)."""
    secret = override_secret if override_secret is not None else sender_agent.signing_secret
    claimed = claimed_sender_id or sender_agent.id
    signature = sign_payload(secret, claimed, recipient_id, payload)
    payload_hash = compute_payload_hash(payload)
    return signature, payload_hash


def verify_and_record_message(
    db: Session,
    *,
    task_id: Optional[str],
    actual_sender_id: str,
    claimed_sender_id: str,
    recipient_id: str,
    message_type: str,
    content: str,
    payload: dict[str, Any],
    signature: str,
    record_audit_on_failure: bool = True,
) -> Tuple[AgentMessage, bool, Optional[str]]:
    """
    Verify an incoming agent message using the claimed sender's registered secret.
    Persists the message record regardless of outcome so audits remain complete.
    """
    payload_hash = compute_payload_hash(payload)
    claimed_agent = db.query(Agent).filter(Agent.id == claimed_sender_id).first()

    verified = False
    rejection_reason: Optional[str] = None

    if claimed_agent is None:
        rejection_reason = f"Claimed sender '{claimed_sender_id}' is not registered in AgentMesh."
    elif claimed_agent.identity_status == "revoked":
        rejection_reason = f"Claimed sender '{claimed_sender_id}' identity has been revoked."
    elif claimed_agent.status == "suspended":
        rejection_reason = f"Claimed sender '{claimed_sender_id}' is currently suspended."
    else:
        sig_ok = verify_payload_signature(
            secret=claimed_agent.signing_secret,
            claimed_sender_id=claimed_sender_id,
            recipient_id=recipient_id,
            payload=payload,
            signature=signature,
        )
        if not sig_ok:
            rejection_reason = (
                f"HMAC-SHA256 signature verification failed for claimed sender '{claimed_sender_id}'. "
                f"Message integrity or sender identity could not be authenticated."
            )
        elif actual_sender_id != claimed_sender_id:
            rejection_reason = (
                f"Sender attribution mismatch: transport sender '{actual_sender_id}' "
                f"attempted to claim identity '{claimed_sender_id}'."
            )
        else:
            verified = True

    msg = AgentMessage(
        id=generate_id("MSG"),
        task_id=task_id,
        sender_id=actual_sender_id,
        claimed_sender_id=claimed_sender_id,
        recipient_id=recipient_id,
        message_type=message_type,
        content=content,
        payload_json=safe_json_dumps(payload),
        payload_hash=payload_hash,
        signature=signature,
        signature_verified=verified,
        verification_status="verified" if verified else "rejected",
        rejection_reason=rejection_reason,
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)
    db.flush()

    if not verified and record_audit_on_failure:
        log_audit_event(
            db,
            event_type="signature_rejected",
            category="identity",
            actor=actual_sender_id,
            target=claimed_sender_id,
            description=rejection_reason or "Invalid message signature rejected.",
            outcome="blocked",
            related_task_id=task_id,
            evidence_ref=msg.id,
            details={
                "message_id": msg.id,
                "payload_hash": payload_hash,
                "claimed_sender_id": claimed_sender_id,
                "actual_sender_id": actual_sender_id,
            },
        )
    elif verified and claimed_agent is not None:
        claimed_agent.last_active_at = datetime.now(timezone.utc)

    return msg, verified, rejection_reason
