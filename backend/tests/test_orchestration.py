from __future__ import annotations

from app.models.audit import AuditLog
from app.models.reputation import ReputationEvent
from app.schemas.task import TaskCreate
from app.services.orchestrator import (
    cancel_task,
    create_task,
    execute_task,
    pause_task,
    resume_task,
    serialize_task_detail,
)
from tests.base import IsolatedDBTestCase


class TestOrchestration(IsolatedDBTestCase):
    def test_full_three_agent_collaboration_not_ready(self):
        task = create_task(
            self.db,
            TaskCreate(
                title="Release v3.0.0 — Critical CVE & Failing Tests",
                description="Release assessment with requirements, security vulnerability audit, and QA test validation.",
                required_capabilities=["requirement analysis", "security analysis", "test validation"],
                priority="critical",
                evidence_payload={
                    "release_scope": "v3.0.0",
                    "critical_cves": 2,
                    "total_tests": 50,
                    "passed_tests": 46,
                    "failed_tests": 4,
                },
            ),
        )
        execute_task(self.db, task)
        self.db.commit()

        detail = serialize_task_detail(self.db, task)
        self.assertEqual(detail["final_decision"], "NOT READY")
        self.assertEqual(len(detail["contributions"]), 3)
        self.assertEqual(len(detail["verifications"]), 3)
        self.assertTrue(all(v["passed"] for v in detail["verifications"]))
        self.assertGreaterEqual(len(detail["messages"]), 3)

        rep_count = self.db.query(ReputationEvent).filter(ReputationEvent.task_id == task.id).count()
        self.assertEqual(rep_count, 3)

        audit_count = self.db.query(AuditLog).filter(AuditLog.related_task_id == task.id).count()
        self.assertGreater(audit_count, 5)

    def test_pause_resume_and_cancel_controls(self):
        task = create_task(
            self.db,
            TaskCreate(
                title="Pausable Release Review",
                description="Check requirements, security permissions, and test coverage.",
                required_capabilities=["requirement analysis", "security analysis", "test validation"],
                auto_discover=False,
            ),
        )
        pause_task(self.db, task, "Hold for stakeholder meeting")
        self.assertEqual(task.status, "paused")

        with self.assertRaises(ValueError):
            execute_task(self.db, task)

        resume_task(self.db, task, "Meeting done")
        self.assertIn(task.status, {"completed", "needs_human_review"})

        task2 = create_task(
            self.db,
            TaskCreate(
                title="Cancelled Release Review",
                description="Release cancelled mid-flight for security review.",
                auto_discover=False,
            ),
        )
        cancel_task(self.db, task2, "Superseded by hotfix")
        self.assertEqual(task2.status, "cancelled")
        with self.assertRaises(ValueError):
            execute_task(self.db, task2)
