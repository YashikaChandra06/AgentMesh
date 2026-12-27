from __future__ import annotations

from app.schemas.agent import AgentCreate
from app.services.agent_registry import register_agent, suspend_agent
from app.services.discovery_engine import match_agents_for_task
from tests.base import IsolatedDBTestCase


class TestDiscovery(IsolatedDBTestCase):
    def test_matches_all_three_default_agents(self):
        result = match_agents_for_task(
            self.db,
            title="AI Software Release Readiness",
            description="Review release requirements, security permissions, and automated test validation.",
            required_capabilities=["requirement analysis", "security analysis", "test validation"],
            persist=False,
        )
        matched_ids = {m["agent_id"] for m in result["matched_agents"]}
        self.assertEqual(matched_ids, {"AGENT-REQ-001", "AGENT-SEC-002", "AGENT-QA-003"})
        self.assertEqual(len(result["rejected_agents"]), 0)

    def test_suspended_agent_is_rejected_with_reason(self):
        from app.models.agent import Agent

        sec = self.db.query(Agent).filter(Agent.id == "AGENT-SEC-002").first()
        suspend_agent(self.db, sec, "Security hold")
        self.db.commit()

        result = match_agents_for_task(
            self.db,
            required_capabilities=["security analysis", "requirement analysis"],
            persist=False,
        )
        rejected_ids = {r["agent_id"]: r["rejection_reason"] for r in result["rejected_agents"]}
        self.assertIn("AGENT-SEC-002", rejected_ids)
        self.assertIn("suspended", rejected_ids["AGENT-SEC-002"].lower())

    def test_missing_permissions_rejected(self):
        register_agent(
            self.db,
            AgentCreate(
                id="AGENT-UNPERM-009",
                name="No-Permission Scanner",
                owner="External",
                capabilities=["security analysis"],
                permissions=[],
            ),
        )
        self.db.commit()
        result = match_agents_for_task(
            self.db,
            required_capabilities=["security analysis"],
            persist=False,
        )
        rejected_ids = {r["agent_id"]: r["rejection_reason"] for r in result["rejected_agents"]}
        self.assertIn("AGENT-UNPERM-009", rejected_ids)
        self.assertIn("permission", rejected_ids["AGENT-UNPERM-009"].lower())
