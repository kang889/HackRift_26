"""Integration tests against a migrated disposable Supabase/PostgreSQL database."""

import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import psycopg
from fastapi.testclient import TestClient

from app.main import _from_environment
from app.postgres_store import PostgresStore
from app.sessions import ApiError


@unittest.skipUnless(os.getenv("R5_TEST_DB_URL"), "requires migrated PostgreSQL")
class PostgresInterviewTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ,
            BACKEND_SHARED_SECRET="proxy",
            ADMIN_TOKEN="admin",
            DEMO_MODE="1",
            SUPABASE_DB_URL=os.environ["R5_TEST_DB_URL"],
        )
        env.start()
        self.addCleanup(env.stop)
        self.store = PostgresStore(os.environ["R5_TEST_DB_URL"])
        self.client = self.connect()
        session = self.client.post(
            "/sessions", json={"survey_id": "patient_history", "consent": True}
        ).json()
        self.sid = session["session_id"]
        self.base = f"/sessions/{self.sid}"
        self.headers = {"Authorization": f"Bearer {session['session_token']}"}
        response = self.post("/confirm-language", json={"language": "en"})
        self.assertEqual(response.status_code, 200)

    def connect(self):
        # A fresh app has its own repository object and no shared session memory.
        client = TestClient(
            _from_environment(),
            headers={"X-Backend-Secret": "proxy"},
        )
        self.addCleanup(client.close)
        return client

    def post(self, path, **args):
        return self.client.post(self.base + path, headers=self.headers, **args)

    def state(self):
        return self.client.get(self.base, headers=self.headers).json()

    def test_disagreement_reconnect_correction_and_duplicate_confirmation(self):
        file = Path(__file__).resolve().parents[1] / "integration/r5/scenarios.json"
        cases = {c["id"]: c for c in json.loads(file.read_text("utf-8"))["cases"]}
        patient, helper = cases["id_patient_no_medicine"], cases["id_helper_report"]
        language = self.post(
            "/confirm-language",
            json={
                "language": "id",
                "source": "manual",
                "expected_language_revision": 1,
            },
        )
        self.assertEqual(language.status_code, 200)
        # Skip to the question identified by the fictional disagreement fixture.
        for _ in range(3):
            q = self.state()["question"]
            self.assertEqual(
                self.post(
                    f"/questions/{q['id']}/decision",
                    json={
                        "action": "skip",
                        "question_revision": q["revision"],
                        "request_id": q["id"],
                    },
                ).status_code,
                200,
            )
        self.assertEqual(self.state()["question"]["id"], patient["question_id"])

        form = {
            "question_id": "medications",
            "entered_by": "helper",
            "relationship": "caregiver",
            "request_id": "turn-1",
        }
        audio = (file.parent / patient["audio"]).read_bytes()

        def record():
            return self.post(
                "/answers",
                data=form,
                files={"audio": ("fictional.wav", audio, "audio/wav")},
            ).json()

        # Demo inference asks for clarification. Reconnect mid-turn, then make
        # the patient correction explicitly instead of relying on model accuracy.
        self.assertEqual(record()["status"], "clarify")
        self.client = self.connect()
        self.assertEqual(self.state()["progress"]["answered"], 3)
        form["request_id"] = "turn-2"
        pending = record()["pending_answer"]
        self.assertEqual(pending["contributor"], patient["contributor"])
        self.client = self.connect()
        self.assertEqual(self.state()["pending_answer"], pending)
        path = f"/answers/{pending['id']}"
        corrections = {
            name: {"value": None, "assertion": "insufficient_detail"}
            for name in pending["provisional_interpretation"]["fields"]
        }
        corrections.update(patient["expected"]["fields"])
        fixed = self.post(
            path + "/corrections",
            json={
                "request_id": "correct",
                "revision": pending["revision"],
                "native_text": patient["transcript"],
                "structured_correction": corrections,
            },
        ).json()["pending_answer"]
        decision = {
            "action": "confirm",
            "revision": pending["revision"],
            "request_id": "stale",
        }
        self.assertEqual(self.post(path + "/confirm", json=decision).status_code, 409)

        helper_path = "/questions/medications/accounts"
        payload = {
            "request_id": "caregiver-account",
            "relationship": "caregiver",
            "source_kind": "observation",
            "source_language": helper["language"],
            "native_text": helper["transcript"],
            "disputed": True,
        }
        entry = self.post(helper_path, json=payload).json()["account"]
        self.assertEqual(self.post(helper_path, json=payload).json()["account"], entry)
        self.assertEqual(self.state()["pending_answer"], fixed)

        decision.update(revision=fixed["revision"], request_id="confirm")
        clients = [self.client, self.connect()]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda c: c.post(
                        self.base + path + "/confirm",
                        json=decision,
                        headers=self.headers,
                    ),
                    clients,
                )
            )
        self.assertEqual([r.status_code for r in results], [200, 200])
        self.assertEqual(results[0].json(), results[1].json())
        self.assertEqual(self.state()["progress"]["answered"], 4)
        self.assertEqual(self.state()["helper_accounts"]["medications"], [entry])

        with self.store.transaction(self.sid) as session:
            saved = session.answers["medications"]
            self.assertEqual(saved["transcript"], patient["transcript"])
            self.assertEqual(saved["value"]["medication_name"]["assertion"], "absent")
            self.assertEqual(saved["contributor"], patient["contributor"])
            self.assertEqual(saved["status"], "patient_confirmed")
            self.assertEqual(saved["revision"], fixed["revision"])
            self.assertEqual(saved["paramedic_verification_status"], "not_reviewed")
            self.assertEqual(saved["source_language"], "id")
            self.assertTrue(saved["needs_paramedic_verification"])
            self.assertEqual(entry["native_text"], helper["transcript"])
            self.assertEqual(entry["source"], "helper")
            self.assertTrue(entry["disputed"])

        admin = {"Authorization": "Bearer admin"}
        review_path = f"/admin/sessions/{self.sid}/review"
        response = self.client.get(review_path, headers=admin)
        self.assertEqual(response.status_code, 200)
        medication = next(
            a for a in response.json()["answers"] if a["question_id"] == "medications"
        )
        self.assertIn("Disputed account", medication["flags"])
        self.assertEqual(
            medication["helper_accounts"][0]["native_text"], helper["transcript"]
        )
        verify = f"/admin/sessions/{self.sid}/answers/medications/verification"
        self.assertEqual(
            self.client.post(
                verify,
                headers=admin,
                json={
                    "status": "needs_correction",
                    "reviewer": "Fixture reviewer",
                    "expected_review_version": medication["staff_review"]["version"],
                },
            ).status_code,
            200,
        )
        with self.store.transaction(self.sid) as session:
            self.assertEqual(
                session.answers["medications"]["paramedic_verification_status"],
                "needs_correction",
            )
            self.assertEqual(session.answers["medications"]["value"], saved["value"])

    def test_failed_database_write_rolls_back_progress(self):
        with (
            self.assertRaises(ApiError) as error,
            self.store.transaction(self.sid) as s,
        ):
            s.current_index = 1
            s.answers["onset"] = {"question_id": "invalid"}  # Violates DB constraint.
        self.assertEqual(error.exception.status, 503)
        with self.store.transaction(self.sid) as s:
            self.assertEqual(s.current_index, 0)
            self.assertFalse(s.answers)

    def test_session_and_admin_authorization(self):
        other = self.client.post(
            "/sessions", json={"consent": True, "survey_id": "patient_history"}
        ).json()
        wrong = {"Authorization": f"Bearer {other['session_token']}"}
        self.assertEqual(self.client.get(self.base, headers=wrong).status_code, 401)
        self.assertEqual(
            self.client.get("/admin/responses", headers=self.headers).status_code, 401
        )
        page = self.client.get(
            "/admin/responses", headers={"Authorization": "Bearer admin"}
        ).json()
        self.assertTrue(any(r["id"] == self.sid for r in page["responses"]))

    @unittest.skipUnless(
        os.getenv("R5_TEST_CLIENT_DB_URL"), "requires untrusted DB role"
    )
    def test_rls_denies_untrusted_role_with_direct_table_grants(self):
        with psycopg.connect(os.environ["R5_TEST_CLIENT_DB_URL"]) as conn:
            self.assertEqual(
                conn.execute("SELECT count(*) FROM hackrift.sessions").fetchone()[0], 0
            )
            self.assertEqual(
                conn.execute("SELECT count(*) FROM hackrift.answers").fetchone()[0], 0
            )
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute("""INSERT INTO hackrift.sessions (id, created_at, state)
                                VALUES ('forbidden', now(), '{"id":"forbidden"}')""")
