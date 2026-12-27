from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, status

from app.config import get_settings
from app.utils.signatures import make_operator_token, verify_operator_token

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def require_operator(
    x_operator_token: str | None = Header(default=None, alias="X-Operator-Token"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str:
    """
    Verify operator authorization for privileged state-mutating endpoints.
    Accepts either X-Operator-Token or Authorization: Bearer <token>.
    """
    token = x_operator_token
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    operator = verify_operator_token(get_settings().effective_operator_secret, token)
    if not operator:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid operator session token required for this privileged action. Call GET /api/auth/session first.",
        )
    return operator


@router.get("/session")
def get_demo_operator_session():
    cfg = get_settings()
    token = make_operator_token(cfg.effective_operator_secret, "Human Operator")
    return {
        "operator": "Human Operator",
        "role": "supervisor",
        "environment": cfg.environment,
        "token": token,
    }
