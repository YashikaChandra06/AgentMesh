from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseAgent(ABC):
    agent_id: str
    stage: str
    display_role: str

    @abstractmethod
    def analyze(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Return a structured contribution dictionary with:
        - stage: str
        - verdict: 'pass' | 'warning' | 'fail' | 'ready' | 'not_ready' | 'needs_review'
        - confidence: float (0..1)
        - summary: str
        - findings: list[{title, severity, status, detail, evidence}]
        - evidence_refs: list[str]
        - reasoning_source: 'deterministic' | 'gemini+deterministic'
        """

    @staticmethod
    def combine_text(task_data: Dict[str, Any]) -> str:
        evidence = task_data.get("evidence_payload") or {}
        parts: List[str] = [
            str(task_data.get("title", "")),
            str(task_data.get("description", "")),
            str(task_data.get("constraints", "")),
            str(task_data.get("expected_output", "")),
        ]
        for k, v in evidence.items():
            parts.append(f"{k}: {v}")
        return "\n".join(parts).lower()
