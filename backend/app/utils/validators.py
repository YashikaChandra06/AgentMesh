from __future__ import annotations

import json
import re
from typing import Any


def safe_json_loads(raw: str | None, default: Any):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return default


def safe_json_dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


def normalize_token(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()


def slug_id(prefix: str, raw: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9-]+", "-", raw.strip().upper()).strip("-")
    if not cleaned:
        cleaned = "ITEM"
    return f"{prefix}-{cleaned}" if not cleaned.startswith(f"{prefix}-") else cleaned


def clamp_score(score: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return round(max(minimum, min(maximum, score)), 2)


REQUIRED_CONTRIBUTION_FIELDS = (
    "verdict",
    "summary",
    "findings",
    "evidence_refs",
    "confidence",
)

VALID_VERDICTS = {
    "pass",
    "warning",
    "fail",
    "ready",
    "not_ready",
    "needs_review",
}
