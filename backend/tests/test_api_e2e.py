from __future__ import annotations

import os
import tempfile
import unittest

from fastapi.testclient import TestClient


class TestAPIEndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_file = os.path.join(self._tmpdir.name, "e2e.db").replace("\\", "/")
        os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"

        from app.config import get_settings
        from app.database import Base, _make_engine
        from app.main import app
        from app.services.seed import seed_database
        from sqlalchemy.orm import sessionmaker

        get_settings.cache_clear()
        self.engine = _make_engine(os.environ["DATABASE_URL"])
        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(bind=self.engine, autoflush=False, autocommit=False, future=True)
        seed_db = self.Session()
        seed_database(seed_db)
        seed_db.close()

        def override_get_db():
            db = self.Session()
            try:
                yield db
            finally:
                db.close()

        from app.database import get_db

        self._app = app
        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self._app.dependency_overrides.clear()
        self.engine.dispose()
        self._tmpdir.cleanup()

    def test_complete_api_workflow(self):
        # 1. Health check
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)

        # 2. Privileged endpoints reject missing operator token
        unauth = self.client.post("/api/security/attacks/impersonation", json={})
        self.assertEqual(unauth.status_code, 401)

        # 3. Acquire demo operator token
        session = self.client.get("/api/auth/session")
        self.assertEqual(session.status_code, 200)
        headers = {"X-Operator-Token": session.json()["token"]}

        # 4. Overview & seeded agents (no secrets exposed)
        ov = self.client.get("/api/overview").json()
        self.assertEqual(ov["metrics"]["registered_agents"], 3)
        self.assertEqual(len(ov["recent_tasks"]), 1)
        self.assertEqual(ov["recent_tasks"][0]["final_decision"], "READY FOR RELEASE")

        agents = self.client.get("/api/agents").json()
        self.assertEqual(len(agents), 3)
        for a in agents:
            self.assertNotIn("signing_secret", a)

        # 5. Discovery endpoint matches all 3 specialists
        dm = self.client.post(
            "/api/discovery/match",
            json={
                "title": "Software Release Review",
                "required_capabilities": [
                    "requirement analysis",
                    "security analysis",
                    "test validation",
                ],
            },
        )
        self.assertEqual(dm.status_code, 200)
        self.assertEqual(len(dm.json()["matched_agents"]), 3)

        # 6. Create & execute risky task -> NOT READY
        created = self.client.post(
            "/api/tasks",
            headers=headers,
            json={
                "title": "E2E Risky Release v3.0",
                "description": "Assess requirements, security permissions, and failing tests.",
                "required_capabilities": [
                    "requirement analysis",
                    "security analysis",
                    "test validation",
                ],
                "priority": "critical",
                "evidence_payload": {
                    "release_scope": "v3.0",
                    "critical_cves": 1,
                    "total_tests": 20,
                    "passed_tests": 18,
                    "failed_tests": 2,
                },
            },
        )
        self.assertEqual(created.status_code, 201)
        task_id = created.json()["id"]
        self.assertEqual(len(created.json()["discovery_result"]["matched_agents"]), 3)

        executed = self.client.post(f"/api/tasks/{task_id}/execute", headers=headers, json={})
        self.assertEqual(executed.status_code, 200)
        self.assertEqual(executed.json()["final_decision"], "NOT READY")
        self.assertEqual(len(executed.json()["contributions"]), 3)

        # 7. Run all three attacks
        attacks = self.client.post("/api/security/attacks/run-all", headers=headers)
        self.assertEqual(attacks.status_code, 200)
        self.assertTrue(attacks.json()["all_defended"])
        self.assertEqual(attacks.json()["blocked_count"], 3)

        # 8. Reputation & Audit CSV export
        rep = self.client.get("/api/reputation")
        self.assertEqual(rep.status_code, 200)
        self.assertGreaterEqual(len(rep.json()["rankings"]), 3)

        csv_res = self.client.get("/api/audit/export")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("text/csv", csv_res.headers["content-type"])
        self.assertIn("attack_impersonation_blocked", csv_res.text)
        self.assertIn("attack_fake_reviews_blocked", csv_res.text)
        self.assertIn("attack_bad_work_rejected", csv_res.text)
