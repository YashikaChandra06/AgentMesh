from __future__ import annotations

from app.models.agent import Agent
from app.models.audit import AuditLog
from app.services.attack_simulator import (
    run_all_attacks,
    run_bad_work_attack,
    run_fake_reviews_attack,
    run_impersonation_attack,
)
from tests.base import IsolatedDBTestCase


class TestAttacks(IsolatedDBTestCase):
    def test_impersonation_attack_blocked_without_hurting_victim(self):
        victim = self.db.query(Agent).filter(Agent.id == "AGENT-SEC-002").first()
        victim_before = victim.reputation_score

        res = run_impersonation_attack(self.db)
        self.db.commit()

        self.assertTrue(res["blocked"])
        self.assertEqual(res["detection_status"], "blocked")
        self.assertLess(res["reputation_impact"], 0)
        self.db.refresh(victim)
        self.assertEqual(victim.reputation_score, victim_before)

    def test_fake_reviews_attack_mitigated(self):
        res = run_fake_reviews_attack(self.db)
        self.db.commit()

        self.assertTrue(res["blocked"])
        self.assertGreaterEqual(res["details"]["rejected_count"], 4)
        self.assertEqual(
            res["details"]["target_score_before"],
            res["details"]["target_score_after"],
        )

    def test_bad_work_attack_rejected(self):
        res = run_bad_work_attack(self.db)
        self.db.commit()

        self.assertTrue(res["blocked"])
        self.assertLess(res["reputation_impact"], 0)
        self.assertGreater(len(res["details"]["failed_checks"]), 0)

    def test_run_all_attacks_and_audit_entries(self):
        before_audit = self.db.query(AuditLog).count()
        report = run_all_attacks(self.db)
        self.db.commit()
        after_audit = self.db.query(AuditLog).count()

        self.assertTrue(report["all_defended"])
        self.assertEqual(report["blocked_count"], 3)
        self.assertGreater(after_audit, before_audit)
