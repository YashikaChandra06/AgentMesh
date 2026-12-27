from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from typing import Any


def generate_signing_secret() -> str:
    """Generate a 256-bit cryptographically random signing secret."""
    return secrets.token_hex(32)


def compute_public_fingerprint(agent_id: str, signing_secret: str) -> str:
    """Derive a public non-reversible identity fingerprint for display."""
    material = f"agentmesh:v1:{agent_id}:{signing_secret}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def canonical_payload_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_payload_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_payload_json(payload).encode("utf-8")).hexdigest()


def sign_payload(secret: str, agent_id: str, recipient_id: str, payload: dict[str, Any]) -> str:
    """Sign a structured agent message using HMAC-SHA256."""
    body = canonical_payload_json(payload)
    message = f"{agent_id}|{recipient_id}|{body}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_payload_signature(
    secret: str,
    claimed_sender_id: str,
    recipient_id: str,
    payload: dict[str, Any],
    signature: str,
) -> bool:
    """Constant-time verification of HMAC-SHA256 message signature."""
    expected = sign_payload(secret, claimed_sender_id, recipient_id, payload)
    return hmac.compare_digest(expected, signature)


def make_operator_token(secret: str, operator_name: str = "Human Operator") -> str:
    """Generate a signed operator token for local privileged actions."""
    sig = hmac.new(
        secret.encode("utf-8"),
        f"operator:{operator_name}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"op.{operator_name}.{sig}"


def verify_operator_token(secret: str, token: str | None) -> str | None:
    if not token or not token.startswith("op."):
        return None
    parts = token.split(".", 2)
    if len(parts) != 3:
        return None
    _, operator_name, provided_sig = parts
    expected_token = make_operator_token(secret, operator_name)
    expected_sig = expected_token.split(".", 2)[2]
    if hmac.compare_digest(expected_sig, provided_sig):
        return operator_name
    return None
