"""R5: durable storage, template summary, paramedic verification, demo loop."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.demo import FAKE, services
from app.main import create_app
from app.repository import SqliteStore


class R5Tests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ, {"BACKEND_SHARED_SECRET": "proxy", "ADMIN_TOKEN": "admin"}
        )
        env.start()
        self.addCleanup(env.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "s.db"

    def app(self):
        store = SqliteStore(self.path)
        self.addCleanup(store.close)
        return TestClient(
            create_app(store=store, **services()),
            headers={"X-Backend-Secret": "proxy"},
        )

    def test_full_loop_survives_restart_and_is_verified(self):
        client = self.app()
        made = client.post(
            "/sessions", json={"survey_id": "patient_history", "consent": True}
        ).json()
        base = f"/sessions/{made['session_id']}"
        auth = {"Authorization": f"Bearer {made['session_token']}"}
        client.post(f"{base}/confirm-language", json={"language": "en"}, headers=auth)
        draft = client.post(
            f"{base}/answers",
            headers=auth,
            files={"audio": ("a.webm", b"x", "audio/webm")},
            data={"question_id": "chief_complaint", "request_id": "1"},
        ).json()
        pending = draft["pending_answer"]
        fixed = client.post(
            f"{base}/answers/{pending['id']}/corrections",
            headers=auth,
            json={"revision": 1, "request_id": "2", "native_text": "chest pain"},
        ).json()["pending_answer"]

        admin = {"Authorization": "Bearer admin"}

        def only():
            listed = client.get("/admin/responses", headers=admin).json()
            return listed["responses"][0]

        self.assertIn(
            "UNCONFIRMED DRAFT: Main concern: chest pain", only()["summary_en"]
        )
        self.assertNotIn("Patient confirmed", only()["summary_en"])

        confirm = {
            "revision": fixed["revision"],
            "request_id": "3",
            "action": "confirm",
        }
        client.post(f"{base}/answers/{fixed['id']}/confirm", headers=auth, json=confirm)

        client = self.app()  # Restart: same file, new process state.
        replay = client.post(
            f"{base}/answers/{fixed['id']}/confirm", headers=auth, json=confirm
        )
        self.assertEqual(replay.json()["progress"]["answered"], 1)
        summary = only()["summary_en"]
        self.assertIn("Patient confirmed: Main concern: chest pain", summary)
        self.assertIn("When did this start? Asked, awaiting an answer", summary)
        self.assertIn("Do you have any existing medical conditions? Not asked", summary)
        self.assertNotIn(FAKE, summary)

        url = (
            f"/admin/sessions/{made['session_id']}/answers/chief_complaint/verification"
        )
        body = {"status": "verified", "reviewer": "Tester"}
        self.assertEqual(client.post(url, json=body, headers=auth).status_code, 401)
        self.assertEqual(client.post(url, json=body, headers=admin).status_code, 200)
        self.assertIn("[paramedic: verified]", only()["summary_en"])
        # Verification never rewrites what the patient confirmed.
        record = only()["answers"]["chief_complaint"]
        self.assertEqual(record["value"]["main_concern"]["value"], "chest pain")
        missing = url.replace("chief_complaint", "allergies")
        self.assertEqual(
            client.post(missing, json=body, headers=admin).status_code, 404
        )

    def test_failed_block_rolls_back(self):
        client = self.app()
        made = client.post(
            "/sessions", json={"survey_id": "patient_history", "consent": True}
        ).json()
        store = SqliteStore(self.path)
        self.addCleanup(store.close)
        with self.assertRaises(RuntimeError):
            with store.transaction(made["session_id"]) as session:
                session.current_index = 3
                raise RuntimeError("write failed")
        self.assertEqual(store.page(0, 1)[0].current_index, 0)


if __name__ == "__main__":
    unittest.main()
