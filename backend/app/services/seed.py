from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.agent import Agent
from app.models.task import Task
from app.schemas.agent import AgentCreate
from app.schemas.task import TaskCreate
from app.services.agent_registry import register_agent
from app.services.audit_service import get_system_settings
from app.services.orchestrator import create_task, execute_task


DEFAULT_AGENTS = [
    AgentCreate(
        id="AGENT-REQ-001",
        name="Requirements Analyst",
        role="Requirements & Scope Specialist",
        owner="Release Engineering Team",
        description=(
            "Analyzes release specifications, identifies missing functional requirements "
            "and rollback gaps, evaluates scope boundaries, and produces structured requirement reports."
        ),
        responsibilities=[
            "Analyze release requirements",
            "Identify missing specifications",
            "Evaluate release scope",
            "Generate structured requirements reports",
        ],
        capabilities=[
            "requirement analysis",
            "documentation",
            "scope validation",
        ],
        permissions=[
            "read:release_spec",
            "write:analysis_report",
            "send:agent_message",
        ],
        identity_status="verified",
    ),
    AgentCreate(
        id="AGENT-SEC-002",
        name="Security Auditor",
        role="Security & Permissions Auditor",
        owner="Application Security Team",
        description=(
            "Identifies security risks, audits IAM/RBAC access permissions, detects exposed secrets "
            "and dependency CVEs, and evaluates security evidence prior to release approval."
        ),
        responsibilities=[
            "Identify security risks",
            "Review access permissions",
            "Detect potential vulnerabilities",
            "Evaluate security evidence",
        ],
        capabilities=[
            "security analysis",
            "permission auditing",
            "risk assessment",
        ],
        permissions=[
            "read:release_spec",
            "read:security_evidence",
            "write:security_report",
            "send:agent_message",
        ],
        identity_status="verified",
    ),
    AgentCreate(
        id="AGENT-QA-003",
        name="QA Validator",
        role="Quality Assurance & Verification Specialist",
        owner="Quality Engineering Team",
        description=(
            "Validates automated test results, identifies failing tests and coverage gaps, "
            "verifies completion criteria, and checks staging evidence against release gates."
        ),
        responsibilities=[
            "Validate test results",
            "Identify failed tests",
            "Verify completion criteria",
            "Review task outputs",
        ],
        capabilities=[
            "test validation",
            "quality assurance",
            "evidence verification",
        ],
        permissions=[
            "read:release_spec",
            "read:test_evidence",
            "write:qa_report",
            "send:agent_message",
        ],
        identity_status="verified",
    ),
]


def seed_database(db: Session) -> None:
    """Seed the three core verified agents and a single real baseline release assessment if empty."""
    get_system_settings(db)

    for spec in DEFAULT_AGENTS:
        existing = db.query(Agent).filter(Agent.id == spec.id).first()
        if existing is None:
            register_agent(db, spec, is_synthetic=False, actor="SYSTEM-BOOTSTRAP")

    # Run one genuine initial 3-agent collaboration so Overview shows real backend data immediately
    if db.query(Task).filter(Task.is_synthetic.is_(False)).count() == 0:
        demo_task = create_task(
            db,
            TaskCreate(
                title="AI Software Release Readiness Assessment — v2.4.0",
                description=(
                    "Evaluate release package v2.4.0 for the Payments & Identity API service. "
                    "Verify release scope, acceptance criteria, rollback plan, RBAC permissions, "
                    "dependency vulnerability scan results, TLS encryption, and automated unit/E2E "
                    "test execution in staging before production deployment."
                ),
                required_capabilities=[
                    "requirement analysis",
                    "security analysis",
                    "test validation",
                ],
                priority="high",
                constraints="Zero critical CVEs, least-privilege IAM, >= 70% test coverage, verified rollback plan.",
                expected_output="Structured readiness verdict with signed agent findings and independent verification.",
                evidence_payload={
                    "release_scope": "Payments API v2.4.0 — OAuth2 token rotation & webhook retry queue",
                    "acceptance_criteria": "Zero P0 defects, latency p95 < 180ms, rollback verified in staging",
                    "rollback_plan": "Blue/green traffic revert to v2.3.9 with feature flag DISABLE_RETRY_V2",
                    "api_docs": "OpenAPI 3.1 contract diff reviewed with zero breaking changes",
                    "security_scan_passed": True,
                    "rbac_reviewed": True,
                    "encryption_verified": True,
                    "critical_cves": 0,
                    "high_cves": 0,
                    "secrets_exposed": False,
                    "overprivileged_permissions": False,
                    "total_tests": 184,
                    "passed_tests": 184,
                    "failed_tests": 0,
                    "test_coverage": 86.4,
                    "e2e_passed": True,
                    "staging_verified": True,
                },
                created_by="Release Manager (Demo)",
                auto_discover=True,
            ),
            is_synthetic=False,
        )
        execute_task(db, demo_task, actor="SYSTEM-BOOTSTRAP")

    db.commit()
