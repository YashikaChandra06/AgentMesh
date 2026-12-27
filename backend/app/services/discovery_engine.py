from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.task import DiscoveryResult
from app.services.audit_service import generate_id, get_system_settings, log_audit_event
from app.utils.validators import normalize_token, safe_json_dumps, safe_json_loads

# Canonical capability taxonomy mapped to keyword/synonym triggers
CAPABILITY_TAXONOMY: Dict[str, List[str]] = {
    "requirement analysis": [
        "requirement", "requirements", "spec", "specification", "acceptance criteria",
        "scope", "release notes", "product", "user story", "functional", "prd",
    ],
    "documentation": [
        "documentation", "docs", "runbook", "changelog", "guide", "readme", "rollback plan",
    ],
    "scope validation": [
        "scope", "readiness", "milestone", "deliverable", "sign off", "signoff", "change log",
    ],
    "security analysis": [
        "security", "vulnerability", "vulnerabilities", "cve", "owasp", "threat",
        "encryption", "tls", "secret", "secrets", "auth", "authentication", "authorization",
    ],
    "permission auditing": [
        "permission", "permissions", "iam", "rbac", "access control", "privilege", "least privilege",
        "role", "policy", "audit",
    ],
    "risk assessment": [
        "risk", "compliance", "exposure", "severity", "mitigation", "security review", "threat model",
    ],
    "test validation": [
        "test", "tests", "testing", "unit test", "integration test", "e2e", "regression",
        "coverage", "failed test", "smoke test", "benchmark",
    ],
    "quality assurance": [
        "qa", "quality", "quality assurance", "defect", "bug", "staging", "acceptance",
    ],
    "evidence verification": [
        "evidence", "artifact", "verification", "verify", "proof", "log", "report", "criteria",
    ],
}

CAPABILITY_REQUIRED_PERMISSIONS: Dict[str, str] = {
    "requirement analysis": "read:release_spec",
    "security analysis": "read:security_evidence",
    "permission auditing": "read:security_evidence",
    "test validation": "read:test_evidence",
    "evidence verification": "read:test_evidence",
}


def extract_required_capabilities(
    *,
    explicit_capabilities: List[str],
    title: str,
    description: str,
    constraints: str = "",
    expected_output: str = "",
) -> List[str]:
    """Extract normalized required capabilities from explicit list + task text."""
    discovered: List[str] = []
    seen: Set[str] = set()

    for cap in explicit_capabilities:
        cleaned = normalize_token(cap)
        if cleaned and cleaned not in seen:
            discovered.append(cleaned)
            seen.add(cleaned)

    combined_text = normalize_token(" ".join([title, description, constraints, expected_output]))
    if combined_text:
        for canonical, keywords in CAPABILITY_TAXONOMY.items():
            if canonical in seen:
                continue
            for kw in keywords:
                norm_kw = normalize_token(kw)
                if norm_kw and f" {norm_kw} " in f" {combined_text} ":
                    discovered.append(canonical)
                    seen.add(canonical)
                    break

    return discovered


GENERIC_WORDS = {
    "analysis", "validation", "assessment", "verification", "auditing",
    "audit", "review", "management", "testing", "reporting", "check",
}


def _capability_similarity(req_cap: str, agent_cap: str) -> float:
    req_norm = normalize_token(req_cap)
    ag_norm = normalize_token(agent_cap)
    if not req_norm or not ag_norm:
        return 0.0
    if req_norm == ag_norm:
        return 1.0
    if req_norm in ag_norm or ag_norm in req_norm:
        return 0.85

    req_tokens = set(req_norm.split()) - GENERIC_WORDS
    ag_tokens = set(ag_norm.split()) - GENERIC_WORDS
    overlap = len(req_tokens & ag_tokens)
    if overlap > 0:
        return round(overlap / max(len(req_tokens), len(ag_tokens), 1), 2)

    # Check shared taxonomy bucket using whole-word token boundaries
    req_padded = f" {req_norm} "
    for canonical, keywords in CAPABILITY_TAXONOMY.items():
        if ag_norm != canonical:
            continue
        bucket = {canonical} | {normalize_token(k) for k in keywords}
        if any(f" {tok} " in req_padded for tok in bucket if tok and tok not in GENERIC_WORDS):
            return 0.72
    return 0.0


def match_agents_for_task(
    db: Session,
    *,
    task_id: Optional[str] = None,
    title: str = "",
    description: str = "",
    required_capabilities: Optional[List[str]] = None,
    constraints: str = "",
    expected_output: str = "",
    include_synthetic: bool = False,
    persist: bool = True,
) -> Dict[str, Any]:
    """
    Genuine capability-based autonomous discovery engine.
    Evaluates eligibility (status, identity verification, permissions),
    computes capability match score and composite trust-weighted score,
    and records both matched and rejected agents with transparent reasons.
    """
    cfg = get_system_settings(db)
    req_caps = extract_required_capabilities(
        explicit_capabilities=required_capabilities or [],
        title=title,
        description=description,
        constraints=constraints,
        expected_output=expected_output,
    )

    if not req_caps:
        req_caps = ["requirement analysis", "security analysis", "test validation"]

    query = db.query(Agent)
    if not include_synthetic:
        query = query.filter(Agent.is_synthetic.is_(False))
    agents = query.order_by(Agent.id.asc()).all()

    matched: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for agent in agents:
        agent_caps: List[str] = safe_json_loads(agent.capabilities_json, [])
        agent_perms: List[str] = safe_json_loads(agent.permissions_json, [])
        rejection_reasons: List[str] = []

        if agent.status != "active":
            rejection_reasons.append(f"Agent status is '{agent.status}' (must be active).")
        if cfg.require_verified_identity and agent.identity_status != "verified":
            rejection_reasons.append(
                f"Identity status is '{agent.identity_status}' (verified identity required)."
            )

        # Match each required capability against this agent's published capabilities
        cap_hits: List[str] = []
        cap_scores: List[float] = []
        for req in req_caps:
            best = 0.0
            for ag_cap in agent_caps:
                sim = _capability_similarity(req, ag_cap)
                if sim > best:
                    best = sim
            if best >= 0.5:
                cap_hits.append(req)
                cap_scores.append(best)

        # Permission check for matched capabilities
        missing_perms: List[str] = []
        for hit in cap_hits:
            needed = CAPABILITY_REQUIRED_PERMISSIONS.get(hit)
            if needed and needed not in agent_perms:
                missing_perms.append(needed)

        if missing_perms:
            rejection_reasons.append(
                f"Missing required permission(s): {', '.join(sorted(set(missing_perms)))}."
            )

        if not cap_hits:
            match_score = 0.0
            if not rejection_reasons:
                rejection_reasons.append("No overlapping capabilities with task requirements.")
        else:
            # Breadth + depth scoring so specialists with exact matches score high
            avg_quality = sum(cap_scores) / len(cap_scores)
            coverage_ratio = len(cap_hits) / max(len(req_caps), 1)
            # Specialists matching 1/3 or 2/3 of a multi-domain task still qualify strongly
            normalized_coverage = min(1.0, coverage_ratio * 2.2)
            match_score = round((0.68 * avg_quality + 0.32 * normalized_coverage) * 100.0, 1)

        if match_score < cfg.min_discovery_score and not rejection_reasons:
            rejection_reasons.append(
                f"Capability match score {match_score:.1f} below minimum threshold ({cfg.min_discovery_score:.1f})."
            )

        composite_score = round(0.72 * match_score + 0.28 * agent.reputation_score, 1)

        if rejection_reasons:
            rejected.append(
                {
                    "agent_id": agent.id,
                    "name": agent.name,
                    "role": agent.role,
                    "status": agent.status,
                    "identity_status": agent.identity_status,
                    "reputation_score": round(agent.reputation_score, 2),
                    "match_score": match_score,
                    "composite_score": composite_score,
                    "matched_capabilities": cap_hits,
                    "rejection_reason": "; ".join(rejection_reasons),
                }
            )
        else:
            selection_reason = (
                f"Matched {len(cap_hits)}/{len(req_caps)} required capabilities ({', '.join(cap_hits)}) "
                f"with {match_score:.1f}% capability score, verified identity, and "
                f"{agent.reputation_score:.1f}/100 reputation."
            )
            matched.append(
                {
                    "agent_id": agent.id,
                    "name": agent.name,
                    "role": agent.role,
                    "status": agent.status,
                    "identity_status": agent.identity_status,
                    "public_fingerprint": agent.public_fingerprint[:16] + "...",
                    "capabilities": agent_caps,
                    "permissions": agent_perms,
                    "reputation_score": round(agent.reputation_score, 2),
                    "match_score": match_score,
                    "composite_score": composite_score,
                    "matched_capabilities": cap_hits,
                    "selection_reason": selection_reason,
                }
            )

    matched.sort(key=lambda x: (-x["composite_score"], -x["match_score"], -x["reputation_score"]))

    notes = (
        f"Evaluated {len(agents)} registered agent(s) across {len(req_caps)} extracted capability "
        f"requirement(s). Ranking formula: 0.72 × Capability Match + 0.28 × Verified Reputation."
    )

    result_id = generate_id("DSC")
    created_at = datetime.now(timezone.utc)

    if persist and task_id:
        dr = DiscoveryResult(
            id=result_id,
            task_id=task_id,
            required_capabilities_json=safe_json_dumps(req_caps),
            matched_agents_json=safe_json_dumps(matched),
            rejected_agents_json=safe_json_dumps(rejected),
            algorithm_notes=notes,
            created_at=created_at,
        )
        db.add(dr)
        db.flush()

        log_audit_event(
            db,
            event_type="agent_discovery",
            category="discovery",
            actor="DISCOVERY-ENGINE",
            target=task_id,
            description=(
                f"Discovered {len(matched)} eligible agent(s) and rejected {len(rejected)} "
                f"for capabilities: {', '.join(req_caps)}."
            ),
            outcome="success" if matched else "warning",
            related_task_id=task_id,
            evidence_ref=result_id,
            details={
                "required_capabilities": req_caps,
                "matched_ids": [m["agent_id"] for m in matched],
                "rejected_ids": [r["agent_id"] for r in rejected],
            },
        )

    return {
        "id": result_id,
        "task_id": task_id,
        "required_capabilities": req_caps,
        "matched_agents": matched,
        "rejected_agents": rejected,
        "algorithm_notes": notes,
        "created_at": created_at,
    }
