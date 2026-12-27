from __future__ import annotations

from typing import Any, Dict, List

from app.agents.base_agent import BaseAgent
from app.services.gemini_service import enhance_summary_with_gemini


class RequirementsAgent(BaseAgent):
    agent_id = "AGENT-REQ-001"
    stage = "requirements_analysis"
    display_role = "Requirements Analyst"

    def analyze(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        text = self.combine_text(task_data)
        evidence = task_data.get("evidence_payload") or {}
        findings: List[Dict[str, Any]] = []
        evidence_refs: List[str] = ["TASK-SPEC", "REQ-CHECKLIST-V1"]

        # Release scope / acceptance criteria
        has_scope = bool(evidence.get("release_scope")) or any(
            k in text for k in ("scope", "release version", "feature", "changelog", "deliverable")
        )
        has_acceptance = bool(evidence.get("acceptance_criteria")) or any(
            k in text for k in ("acceptance criteria", "completion criteria", "definition of done", "sign-off", "signoff")
        )
        has_rollback = bool(evidence.get("rollback_plan")) or any(
            k in text for k in ("rollback", "revert", "backout", "recovery plan", "feature flag")
        )
        missing_specs = evidence.get("missing_requirements") or []
        if isinstance(missing_specs, str):
            missing_specs = [m.strip() for m in missing_specs.split(",") if m.strip()]

        has_api_contract = bool(evidence.get("api_docs")) or any(
            k in text for k in ("api contract", "openapi", "schema", "migration", "backward compat", "versioning")
        )

        # Evaluate criteria
        if has_scope:
            findings.append({
                "title": "Release scope documented",
                "severity": "info",
                "status": "resolved",
                "detail": f"Release scope verified: {evidence.get('release_scope', 'Specified in release description.')}",
                "evidence": "SPEC-SCOPE",
            })
            evidence_refs.append("SPEC-SCOPE")
        else:
            findings.append({
                "title": "Missing explicit release scope",
                "severity": "high",
                "status": "open",
                "detail": "No clear release version, scope boundary, or deliverable list was found in the submission.",
                "evidence": "SPEC-SCOPE-MISSING",
            })

        if has_acceptance:
            findings.append({
                "title": "Acceptance criteria present",
                "severity": "info",
                "status": "resolved",
                "detail": "Measurable acceptance criteria or completion gates are defined for this release.",
                "evidence": "REQ-ACCEPTANCE",
            })
            evidence_refs.append("REQ-ACCEPTANCE")
        else:
            findings.append({
                "title": "Acceptance criteria incomplete",
                "severity": "medium",
                "status": "open",
                "detail": "Acceptance criteria / stakeholder sign-off gates are not clearly defined.",
                "evidence": "REQ-ACCEPTANCE-GAP",
            })

        if has_rollback:
            findings.append({
                "title": "Rollback strategy defined",
                "severity": "info",
                "status": "resolved",
                "detail": f"Rollback plan referenced: {evidence.get('rollback_plan', 'Documented in task payload.')}",
                "evidence": "OPS-ROLLBACK",
            })
            evidence_refs.append("OPS-ROLLBACK")
        else:
            findings.append({
                "title": "Rollback plan missing",
                "severity": "high",
                "status": "open",
                "detail": "No documented rollback, revert, or feature-flag contingency procedure was supplied.",
                "evidence": "OPS-ROLLBACK-MISSING",
            })

        if has_api_contract:
            findings.append({
                "title": "API/schema contract addressed",
                "severity": "info",
                "status": "resolved",
                "detail": "Interface compatibility or migration requirements are noted.",
                "evidence": "API-CONTRACT",
            })
            evidence_refs.append("API-CONTRACT")
        else:
            findings.append({
                "title": "Migration / API contract unverified",
                "severity": "low",
                "status": "open",
                "detail": "Recommend attaching backward-compatibility or schema migration confirmation.",
                "evidence": "API-CONTRACT-NOTE",
            })

        for spec in missing_specs:
            findings.append({
                "title": f"Unresolved requirement: {spec}",
                "severity": "high",
                "status": "open",
                "detail": f"Release package explicitly lists missing specification item: {spec}.",
                "evidence": "REQ-GAP-LIST",
            })

        open_high = sum(1 for f in findings if f["status"] == "open" and f["severity"] in {"high", "critical"})
        open_med = sum(1 for f in findings if f["status"] == "open" and f["severity"] == "medium")

        if open_high > 0:
            verdict = "warning" if open_high == 1 and not missing_specs else "fail"
            confidence = 0.88
            det_summary = (
                f"Requirements review identified {open_high} high-severity gap(s) and {open_med} medium gap(s). "
                "Complete missing specifications and rollback coverage before approving production release."
            )
        elif open_med > 0:
            verdict = "warning"
            confidence = 0.84
            det_summary = (
                f"Core scope is documented, but {open_med} medium-severity requirement gap(s) require "
                "human sign-off prior to release."
            )
        else:
            verdict = "pass"
            confidence = 0.94
            det_summary = (
                "All essential release requirements — scope, acceptance criteria, rollback plan, "
                "and interface documentation — are complete and internally consistent."
            )

        polished = enhance_summary_with_gemini(
            role=self.display_role,
            task_title=str(task_data.get("title", "Release Assessment")),
            deterministic_summary=det_summary,
            findings=findings,
        )

        return {
            "stage": self.stage,
            "verdict": verdict,
            "confidence": confidence,
            "summary": polished or det_summary,
            "findings": findings,
            "evidence_refs": list(dict.fromkeys(evidence_refs)),
            "reasoning_source": "gemini+deterministic" if polished else "deterministic",
        }
