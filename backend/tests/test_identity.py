from __future__ import annotations

from app.models.agent import Agent
from app.services.identity_service import sign_agent_message, verify_and_record_message
from tests.base import IsolatedDBTestCase


class TestIdentity(IsolatedDBTestCase):
    def test_valid_signature_accepted(self):
        req = self.db.query(Agent).filter(Agent.id == "AGENT-REQ-001").first()
        payload = {"task_id": "TASK-1", "verdict": "pass"}
        sig, _ = sign_agent_message(self.db, sender_agent=req, recipient_id="ORCHESTRATOR-CORE", payload=payload)
        msg, ok, reason = verify_and_record_message(
            self.db,
            task_id=None,
            actual_sender_id=req.id,
            claimed_sender_id=req.id,
            recipient_id="ORCHESTRATOR-CORE",
            message_type="collaboration",
            content="Valid signed message",
            payload=payload,
            signature=sig,
        )
        self.assertTrue(ok)
        self.assertIsNone(reason)
        self.assertEqual(msg.verification_status, "verified")

    def test_invalid_signature_rejected(self):
        req = self.db.query(Agent).filter(Agent.id == "AGENT-REQ-001").first()
        payload = {"task_id": "TASK-1", "verdict": "pass"}
        sig, _ = sign_agent_message(
            self.db,
            sender_agent=req,
            recipient_id="ORCHESTRATOR-CORE",
            payload=payload,
            override_secret="forged-wrong-secret-123",
        )
        msg, ok, reason = verify_and_record_message(
            self.db,
            task_id=None,
            actual_sender_id="IMPERSONATOR",
            claimed_sender_id=req.id,
            recipient_id="ORCHESTRATOR-CORE",
            message_type="attack_test",
            content="Forged message",
            payload=payload,
            signature=sig,
        )
        self.assertFalse(ok)
        self.assertIsNotNone(reason)
        self.assertEqual(msg.verification_status, "rejected")
