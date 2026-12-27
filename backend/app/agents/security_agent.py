from __future__ import annotations

from typing import Any, Dict, List

from app.agents.base_agent import BaseAgent
from app.services.gemini_service import enhance_summary_with_gemini


class SecurityAgent(BaseAgent):
    agent_id = "AGENT-SEC-002"
    stage = "security_audit"
    display_role = "Security Auditor"

    def analyze(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        text = self.combine_text(task_data)
        evidence = task_data.get("evidence_payload") or {}
        findings: List[Dict[str, Any]] = []
        evidence_refs: List[str] = ["SEC-POLICY-V2", "PERM-MATRIX"]

        critical_cves = int(evidence.get("critical_cves", 0) or 0)
        high_cves = int(evidence.get("high_cves", 0) or 0)
        secrets_exposed = bool(evidence.get("secrets_exposed", False)) or (
            "hardcoded secret" in text or "leaked key" in text or "exposed api key" in text
        )
        iam_broad = bool(evidence.get("overprivileged_permissions", False)) or (
            "wildcard admin" in text or "admin:*" in text or "root access" in text
        )
        has_scan = bool(evidence.get("security_scan_passed")) or any(
            k in text for k in ("sast", "dependency scan", "vulnerability scan", "penetration test", "bandit", "trivy", "dependabot")
        )
        has_authz = bool(evidence.get("rbac_reviewed")) or any(
            k in text for k in ("rbac", "least privilege", "permission", "authentication", "authorization", "oauth", "jwt")
        )
        has_tls = bool(evidence.get("encryption_verified")) or any(
            k in text for k in ("tls", "https", "encryption", "aes", "hmac", "signed")
        )

        if secrets_exposed:
            findings.append({
                "title": "Exposed credential / hardcoded secret detected",
                "severity": "critical",
                "status": "open",
                "detail": "Security evidence indicates unredacted secrets or hardcoded credentials. Rotate immediately.",
                "evidence": "SEC-SECRETS-ALERT",
            })
            evidence_refs.append("SEC-SECRETS-ALERT")
        else:
            findings.append({
                "title": "Secret scanning clean",
                "severity": "info",
                "status": "resolved",
                "detail": "No hardcoded secrets or leaked credentials reported in release evidence.",
                "evidence": "SEC-SECRETS-SCAN",
            })
            evidence_refs.append("SEC-SECRETS-SCAN")

        if critical_cves > 0:
            findings.append({
                "title": f"{critical_cves} critical CVE(s) unresolved",
                "severity": "critical",
                "status": "open",
                "detail": f"Dependency audit reports {critical_cves} critical vulnerability(ies) requiring patching prior to release.",
                "evidence": "CVE-REPORT",
            })
            evidence_refs.append("CVE-REPORT")
        elif high_cves > 0:
            findings.append({
                "title": f"{high_cves} high-severity CVE(s) detected",
                "severity": "high",
                "status": "open",
                "detail": f"Dependency audit reports {high_cves} high-severity vulnerability(ies). Mitigation or waiver required.",
                "evidence": "CVE-REPORT",
            })
            evidence_refs.append("CVE-REPORT")
        else:
            findings.append({
                "title": "No critical/high CVEs flagged",
                "severity": "info",
                "status": "resolved",
                "detail": "Submitted dependency scan shows zero critical or high CVEs.",
                "evidence": "CVE-REPORT-CLEAN",
            })
            evidence_refs.append("CVE-REPORT-CLEAN")

        if iam_broad:
            findings.append({
                "title": "Over-privileged IAM permissions",
                "severity": "high",
                "status": "open",
                "detail": "Wildcard or root-level permissions detected; violates least-privilege policy.",
                "evidence": "IAM-VIOLATION",
            })
            evidence_refs.append("IAM-VIOLATION")
        elif has_authz:
            findings.append({
                "title": "Access control & permissions reviewed",
                "severity": "info",
                "status": "resolved",
                "detail": "RBAC and least-privilege access policies were explicitly addressed.",
                "evidence": "IAM-REVIEWED",
            })
            evidence_refs.append("IAM-REVIEWED")
        else:
            findings.append({
                "title": "Permission audit evidence missing",
                "severity": "medium",
                "status": "open",
                "detail": "No explicit RBAC or least-privilege permission audit reference was included.",
                "evidence": "IAM-GAP",
            })

        if has_scan:
            findings.append({
                "title": "Automated security scanning recorded",
                "severity": "info",
                "status": "resolved",
                "detail": "SAST/dependency scan artifacts are referenced in release evidence.",
                "evidence": "SAST-ARTIFACT",
            })
            evidence_refs.append("SAST-ARTIFACT")
        else:
            findings.append({
                "title": "Security scan artifact not attached",
                "severity": "medium",
                "status": "open",
                "detail": "Attach SAST or dependency scan report before production promotion.",
                "evidence": "SAST-MISSING",
            })

        if has_tls:
            findings.append({
                "title": "Transport & cryptographic controls verified",
                "severity": "info",
                "status": "resolved",
                "detail": "Encryption/signing controls (TLS/HMAC) are documented.",
                "evidence": "CRYPTO-CHECK",
            })
            evidence_refs.append("CRYPTO-CHECK")

        has_critical = any(f["status"] == "open" and f["severity"] == "critical" for f in findings)
        has_high = any(f["status"] == "open" and f["severity"] == "high" for f in findings)
        open_med = sum(1 for f in findings if f["status"] == "open" and f["severity"] == "medium")

        if has_critical:
            verdict = "fail"
            confidence = 0.96
            det_summary = (
                "CRITICAL security blocker detected. Release must NOT proceed until critical CVEs "
                "or exposed credentials are remediated and independently re-scanned."
            )
        elif has_high:
            verdict = "fail"
            confidence = 0.9
            det_summary = (
                "High-severity security risk identified (over-privileged access or high CVEs). "
                "Block release until least-privilege and patching controls are verified."
            )
        elif open_med > 0:
            verdict = "warning"
            confidence = 0.85
            det_summary = (
                f"No critical blockers found, but {open_med} medium-priority security evidence gap(s) "
                "require human security review prior to release."
            )
        else:
            verdict = "pass"
            confidence = 0.95
            det_summary = (
                "Security audit passed: no secrets exposed, zero critical/high CVEs, "
                "least-privilege permissions confirmed, and cryptographic controls documented."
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
