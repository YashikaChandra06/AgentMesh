from __future__ import annotations

from app.models.agent import Agent
from app.models.task import Task
from app.services.trust_engine import apply_reputation_event, submit_review
from tests.base import IsolatedDBTestCase


class TestReputation(IsolatedDBTestCase):
    def test_unverified_allegation_does_not_reduce_score(self):
        agent = self.db.query(Agent).filter(Agent.id == "AGENT-REQ-001").first()
        before = agent.reputation_score
        ev = apply_reputation_event(
            self.db,
            agent_id=agent.id,
            event_type="impersonation",
            delta=-25.0,
            reason="Unverified report",
            evidence_ref="ALLEGATION-1",
            attributed=False,
        )
        self.assertEqual(ev.delta, 0.0)
        self.assertEqual(ev.verification_status, "pending")
        self.assertEqual(agent.reputation_score, before)

    def test_self_review_and_duplicate_review_blocked(self):
        task = self.db.query(Task).filter(Task.is_synthetic.is_(False)).first()
        _, ok_self, flags_self = submit_review(
            self.db,
            task_id=task.id,
            reviewer_id="AGENT-REQ-001",
            target_agent_id="AGENT-REQ-001",
            rating=5.0,
            allow_reputation_effect=False,
        )
        self.assertFalse(ok_self)
        self.assertTrue(any("self-review" in f.lower() for f in flags_self))

        _, ok_first, _ = submit_review(
            self.db,
            task_id=task.id,
            reviewer_id="AGENT-SEC-002",
            target_agent_id="AGENT-REQ-001",
            rating=5.0,
            allow_reputation_effect=False,
        )
        self.assertTrue(ok_first)

        _, ok_dup, flags_dup = submit_review(
            self.db,
            task_id=task.id,
            reviewer_id="AGENT-SEC-002",
            target_agent_id="AGENT-REQ-001",
            rating=5.0,
            allow_reputation_effect=False,
        )
        self.assertFalse(ok_dup)
        self.assertTrue(any("duplicate" in f.lower() for f in flags_dup))
