from __future__ import annotations

from typing import Any, Dict, List

from app.agents.base_agent import BaseAgent
from app.services.gemini_service import enhance_summary_with_gemini


class QAAgent(BaseAgent):
    agent_id = "AGENT-QA-003"
    stage = "qa_validation"
    display_role = "QA Validator"

    def analyze(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        text = self.combine_text(task_data)
        evidence = task_data.get("evidence_payload") or {}
        findings: List[Dict[str, Any]] = []
        evidence_refs: List[str] = ["QA-GATE-V1", "TEST-MATRIX"]

        total_tests = int(evidence.get("total_tests", 0) or 0)
        passed_tests = int(evidence.get("passed_tests", 0) or 0)
        failed_tests = int(evidence.get("failed_tests", 0) or 0)
        coverage = evidence.get("test_coverage")
        staging_verified = bool(evidence.get("staging_verified", False)) or "staging" in text
        has_e2e = bool(evidence.get("e2e_passed", False)) or any(
            k in text for k in ("e2e", "end-to-end", "integration test", "regression", "smoke test")
        )

        if total_tests > 0:
            pass_rate = round((passed_tests / total_tests) * 100.0, 1)
            evidence_refs.append(f"TEST-RUN-{passed_tests}/{total_tests}")
            if failed_tests > 0:
                sev = "critical" if failed_tests >= 3 else "high"
                findings.append({
                    "title": f"{failed_tests} failing test(s) detected ({pass_rate}% pass rate)",
                    "severity": sev,
                    "status": "open",
                    "detail": f"Test suite reported {passed_tests} passed and {failed_tests} failed out of {total_tests} executed tests.",
                    "evidence": f"TEST-RUN-{passed_tests}/{total_tests}",
                })
            else:
                findings.append({
                    "title": f"All {total_tests} automated tests passing",
                    "severity": "info",
                    "status": "resolved",
                    "detail": f"100% pass rate ({passed_tests}/{total_tests}) verified across submitted test execution logs.",
                    "evidence": f"TEST-RUN-{passed_tests}/{total_tests}",
                })
        elif any(k in text for k in ("all tests pass", "tests passed", "0 failed", "passing")):
            findings.append({
                "title": "Passing test claim noted (no counts attached)",
                "severity": "low",
                "status": "open",
                "detail": "Description asserts passing tests, but structured execution counts were not attached.",
                "evidence": "QA-LOG-SUMMARY",
            })
            evidence_refs.append("QA-LOG-SUMMARY")
        else:
            findings.append({
                "title": "Automated test execution results missing",
                "severity": "medium",
                "status": "open",
                "detail": "No unit/integration test counts or CI test report were provided for verification.",
                "evidence": "QA-LOG-MISSING",
            })

        if coverage is not None:
            cov_val = float(coverage)
            evidence_refs.append(f"COVERAGE-{cov_val:.0f}PCT")
            if cov_val < 70.0:
                findings.append({
                    "title": f"Test coverage below threshold ({cov_val:.1f}%)",
                    "severity": "medium",
                    "status": "open",
                    "detail": f"Reported code coverage is {cov_val:.1f}%, below the 70% release readiness target.",
                    "evidence": f"COVERAGE-{cov_val:.0f}PCT",
                })
            else:
                findings.append({
                    "title": f"Coverage meets target ({cov_val:.1f}%)",
                    "severity": "info",
                    "status": "resolved",
                    "detail": f"Code coverage of {cov_val:.1f}% satisfies the minimum 70% policy.",
                    "evidence": f"COVERAGE-{cov_val:.0f}PCT",
                })

        if has_e2e:
            findings.append({
                "title": "Integration / regression verification referenced",
                "severity": "info",
                "status": "resolved",
                "detail": "End-to-end, integration, or smoke testing evidence is documented.",
                "evidence": "QA-E2E",
            })
            evidence_refs.append("QA-E2E")
        else:
            findings.append({
                "title": "E2E / regression test evidence absent",
                "severity": "medium",
                "status": "open",
                "detail": "Recommend documenting integration, smoke, or regression test verification.",
                "evidence": "QA-E2E-GAP",
            })

        if staging_verified:
            findings.append({
                "title": "Staging environment validated",
                "severity": "info",
                "status": "resolved",
                "detail": "Pre-production staging verification is recorded.",
                "evidence": "STAGING-SIGN",
            })
            evidence_refs.append("STAGING-SIGN")

        open_crit_high = sum(
            1 for f in findings if f["status"] == "open" and f["severity"] in {"critical", "high"}
        )
        open_med = sum(1 for f in findings if f["status"] == "open" and f["severity"] == "medium")

        if failed_tests > 0 or open_crit_high > 0:
            verdict = "fail"
            confidence = 0.94
            det_summary = (
                f"QA validation FAILED: {failed_tests} failing test(s) block release readiness. "
                "Resolve regressions and attach a clean CI run before re-submitting."
            )
        elif open_med > 0:
            verdict = "warning"
            confidence = 0.84
            det_summary = (
                f"No failing tests reported, but {open_med} QA evidence gap(s) (coverage/CI counts/E2E) "
                "warrant human review before releasing."
            )
        else:
            verdict = "pass"
            confidence = 0.95
            det_summary = (
                "QA validation PASSED: automated test suite green, coverage threshold met, "
                "and staging/integration checks verified."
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
            "claimed_failed_tests": failed_tests if total_tests > 0 else None,
            "reasoning_source": "gemini+deterministic" if polished else "deterministic",
        }
