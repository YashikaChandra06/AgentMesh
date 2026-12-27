from __future__ import annotations

from app.schemas.agent import AgentCreate, AgentUpdate
from app.services.agent_registry import reactivate_agent, register_agent, serialize_agent, suspend_agent, update_agent
from tests.base import IsolatedDBTestCase


class TestAgents(IsolatedDBTestCase):
    def test_default_three_agents_seeded(self):
        from app.models.agent import Agent

        agents = self.db.query(Agent).filter(Agent.is_synthetic.is_(False)).all()
        ids = {a.id for a in agents}
        self.assertEqual(ids, {"AGENT-REQ-001", "AGENT-SEC-002", "AGENT-QA-003"})

    def test_register_update_suspend_reactivate(self):
        agent = register_agent(
            self.db,
            AgentCreate(
                id="AGENT-OPS-004",
                name="Release Ops Advisor",
                role="Deployment Specialist",
                owner="Platform Team",
                description="Evaluates deployment windows.",
                capabilities=["documentation", "scope validation"],
                permissions=["read:release_spec"],
            ),
        )
        self.db.commit()
        serialized = serialize_agent(agent)
        self.assertNotIn("signing_secret", serialized)
        self.assertEqual(len(serialized["public_fingerprint"]), 64)

        update_agent(self.db, agent, AgentUpdate(description="Updated description"))
        self.assertEqual(agent.description, "Updated description")

        suspend_agent(self.db, agent, "Routine maintenance")
        self.assertEqual(agent.status, "suspended")

        reactivate_agent(self.db, agent, "Maintenance completed")
        self.assertEqual(agent.status, "active")

    def test_duplicate_agent_id_rejected(self):
        with self.assertRaises(ValueError):
            register_agent(
                self.db,
                AgentCreate(
                    id="AGENT-REQ-001",
                    name="Duplicate",
                    owner="Team",
                ),
            )
