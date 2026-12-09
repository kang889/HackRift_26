import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import create_app
from app.sessions import MemoryStore


class StaffDashboardTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(os.environ, BACKEND_SHARED_SECRET="proxy", ADMIN_TOKEN="staff")
        )
        self.store = MemoryStore()
        self.client = self.enterContext(
            TestClient(
                create_app(store=self.store), headers={"X-Backend-Secret": "proxy"}
            )
        )
        self.staff = {"Authorization": "Bearer staff"}
        session = self.create()
        self.sid = session["session_id"]
        self.patient = {"Authorization": "Bearer " + session["session_token"]}
        self.detail = f"/admin/sessions/{self.sid}/review"
        self.decision = f"/admin/sessions/{self.sid}/answers/medications/verification"
        with self.store.transaction(self.sid) as s:
            s.answers["medications"] = {
                "status": "patient_confirmed",
                "transcript": "Fictional answer",
            }
            s.answers["allergies"] = {"status": "unsure"}

    def create(self):
        return self.client.post(
            "/sessions", json={"survey_id": "patient_history", "consent": True}
        ).json()

    def medication(self):
        detail = self.client.get(self.detail, headers=self.staff)
        self.assertEqual(detail.headers["cache-control"], "no-store")
        return next(
            a for a in detail.json()["answers"] if a["question_id"] == "medications"
        )

    def test_patient_cannot_use_staff_routes(self):
        for auth in [{}, self.patient, {**self.staff, "X-Backend-Secret": "wrong"}]:
            for route in [self.detail, "/admin/interviews"]:
                self.assertEqual(self.client.get(route, headers=auth).status_code, 401)
            self.assertEqual(
                self.client.post(
                    self.decision,
                    headers=auth,
                    json={"reviewer": "A", "status": "verified"},
                ).status_code,
                401,
            )

    def test_queue_and_paging(self):
        self.create()
        self.assertTrue(
            self.client.get("/admin/interviews?limit=1", headers=self.staff).json()[
                "has_more"
            ]
        )
        result = self.client.get(
            "/admin/interviews?limit=1&attention_only=true", headers=self.staff
        )
        self.assertEqual(result.headers["cache-control"], "no-store")
        self.assertFalse(result.json()["has_more"])
        (row,) = result.json()["interviews"]
        self.assertEqual(row["session_id"], self.sid)
        self.assertEqual(
            set(row["flags"]),
            {"Medication review", "Allergy review", "Unresolved answer"},
        )
        self.assertNotIn("Fictional answer", result.text)
        self.assertEqual(
            self.client.get(
                "/admin/interviews?attention_only=true&offset=1", headers=self.staff
            ).json()["interviews"],
            [],
        )

    def test_concurrent_reviews_and_helper_changes(self):
        version = self.medication()["staff_review"]["version"]
        body = {
            "reviewer": "Medic",
            "status": "needs_correction",
            "note": "Check packaging",
            "expected_review_version": version,
        }
        with self.store.transaction(self.sid) as s:
            s.helper_accounts["medications"] = [
                {"disputed": True, "native_text": "Independent account"}
            ]
        self.assertEqual(
            self.client.post(self.decision, headers=self.staff, json=body).status_code,
            409,
        )
        body["expected_review_version"] = self.medication()["staff_review"]["version"]
        self.assertEqual(
            self.client.post(self.decision, headers=self.staff, json=body).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(self.decision, headers=self.staff, json=body).status_code,
            409,
        )
        answer = self.medication()
        self.assertEqual(answer["transcript"], "Fictional answer")
        self.assertIn("Disputed account", answer["flags"])
        self.assertEqual(answer["staff_review"]["note"], "Check packaging")
        self.assertEqual(answer["staff_review"]["reviewer"], "Medic")
        body.update(
            expected_review_version=answer["staff_review"]["version"],
            status="verified",
            note="Rechecked",
        )
        self.assertEqual(
            self.client.post(self.decision, headers=self.staff, json=body).status_code,
            200,
        )
        (previous,) = self.medication()["staff_review"]["prior_decisions"]
        self.assertEqual(previous["note"], "Check packaging")
        patient_read = self.client.get(
            f"/sessions/{self.sid}/review", headers=self.patient
        )
        self.assertNotIn("Check packaging", patient_read.text)
        self.assertNotIn("staff_review", patient_read.text)
        self.assertEqual(
            self.client.post(
                self.decision.replace("medications", "allergies"),
                headers=self.staff,
                json={"reviewer": "Medic", "status": "verified"},
            ).status_code,
            409,
        )
