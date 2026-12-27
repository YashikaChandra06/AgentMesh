from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.config import get_settings

logger = logging.getLogger(__name__)


class GeminiFinding(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    severity: str = Field(..., pattern="^(info|low|medium|high|critical)$")
    detail: str = Field(..., min_length=5, max_length=800)


class GeminiSummaryOutput(BaseModel):
    summary: str = Field(..., min_length=10, max_length=1200)
    recommendations: List[str] = Field(default_factory=list)


def is_gemini_configured() -> bool:
    return bool(get_settings().gemini_api_key.strip())


def enhance_summary_with_gemini(
    *,
    role: str,
    task_title: str,
    deterministic_summary: str,
    findings: List[Dict[str, Any]],
) -> Optional[str]:
    """
    Optional Gemini integration that ONLY polishes narrative summaries.
    Security decisions, signatures, verifications, and reputation changes
    are ALWAYS executed deterministically by backend logic.
    """
    cfg = get_settings()
    if not cfg.gemini_api_key.strip():
        return None

    try:
        import google.generativeai as genai

        genai.configure(api_key=cfg.gemini_api_key.strip())
        model = genai.GenerativeModel(cfg.gemini_model)
        prompt = (
            f"You are the {role} on AgentMesh performing a software release readiness review.\n"
            f"Task: {task_title}\n"
            f"Deterministic baseline summary: {deterministic_summary}\n"
            f"Verified findings JSON: {json.dumps(findings[:8])}\n"
            "Return STRICT JSON with keys 'summary' (concise executive paragraph) and "
            "'recommendations' (array of up to 3 concrete actions). Do NOT alter verdicts or fabricate evidence."
        )
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json", "temperature": 0.2},
        )
        text = getattr(response, "text", "") or ""
        parsed = GeminiSummaryOutput.model_validate_json(text)
        return parsed.summary
    except Exception as exc:  # pragma: no cover - graceful fallback
        logger.warning("Gemini fallback triggered for %s: %s", role, exc)
        return None
