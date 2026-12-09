"""Exercise persisted, versioned intake through the public and staff APIs."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.demo import services
from app.main import create_app
from app.repository import SqliteStore


class IntakeTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ, {"BACKEND_SHARED_SECRET": "proxy", "ADMIN_TOKEN": "staff"}
        )
        env.start()
        self.addCleanup(env.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "sessions.db"
        self.client = self.open()

    def open(self):
        store = SqliteStore(self.path)
        self.addCleanup(store.close)
        return TestClient(
            create_app(store=store, **services()), headers={"X-Backend-Secret": "proxy"}
        )

    def start(self, version=None):
        body = {"survey_id": "patient_history", "consent": True}
        if version:
            body["survey_version"] = version
        response = self.client.post("/sessions", json=body)
        self.assertEqual(response.status_code, 200)
        session = response.json()
        if version:
            self.assertIn("Welcome to Lantern", session["reply"]["text"])
            self.assertEqual(session["reply"]["language"], "en")
        else:
            self.assertNotIn("reply", session)
        self.session_id = session["session_id"]
        self.base = f"/sessions/{self.session_id}"
        self.auth = {"Authorization": f"Bearer {session['session_token']}"}
        self.post("/confirm-language", language="en")

    def post(self, path, **body):
        result = self.client.post(self.base + path, headers=self.auth, json=body)
        self.assertEqual(result.status_code, 200, result.text)
        return result.json()

    def read(self, path=""):
        response = self.client.get(self.base + path, headers=self.auth)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def skip(self, expected):
        question = self.read()["question"]
        self.assertEqual(question["id"], expected)
        return self.post(
            f"/questions/{expected}/decision",
            action="skip",
            request_id=f"skip-{expected}",
            question_revision=question["revision"],
        )

    def test_confirmed_none_needs_patient_confirmation(self):
        self.start("0.3-draft")
        self.post("/respondent", respondent="patient", language_revision=1)
        self.skip("chief_complaint")
        self.skip("onset")
        self.skip("pain_location_severity")
        history = self.read()["question"]
        self.assertEqual(history["id"], "past_medical_history")
        staged = self.post(
            f"/questions/{history['id']}/decision",
            action="none",
            request_id="none1",
            question_revision=history["revision"],
        )
        self.assertEqual(staged["status"], "pending_confirmation")
        # Nothing is saved until the patient confirms this exact revision.
        self.assertEqual(self.read()["progress"]["answered"], 3)
        pending = staged["pending_answer"]
        confirmed = self.post(
            f"/answers/{pending['id']}/confirm",
            revision=pending["revision"],
            request_id="none1-confirm",
            action="confirm",
        )
        self.assertEqual(confirmed["status"], "saved")
        review = self.read("/review")["answers"]
        saved = next(a for a in review if a["question_id"] == "past_medical_history")
        self.assertEqual(saved["status"], "patient_confirmed")
        self.assertEqual(saved["fields"][0]["assertion"], "absent")

    def test_bedside_question_is_a_prompt_and_keeps_the_interview_reply(self):
        self.start("0.3-draft")
        before = self.read()["reply"]
        asked = self.post("/bedside", question="chest_pain")
        self.assertEqual(asked["reply"]["text"], "Are you having chest pain?")
        self.assertEqual(asked["labels"]["not_sure"], "Not sure")
        self.assertNotEqual(asked["reply"]["prompt_id"], before["prompt_id"])
        self.assertEqual(self.read()["reply"], before)
        refused = self.client.post(
            self.base + "/bedside", headers=self.auth, json={"question": "free text"}
        )
        self.assertEqual(refused.status_code, 422)

    def test_none_is_refused_for_other_questions(self):
        self.start("0.3-draft")
        self.post("/respondent", respondent="patient", language_revision=1)
        question = self.read()["question"]
        result = self.client.post(
            self.base + f"/questions/{question['id']}/decision",
            headers=self.auth,
            json={
                "action": "none",
                "request_id": "bad",
                "question_revision": question["revision"],
            },
        )
        self.assertEqual(result.status_code, 422)

    def test_relay_resume_pain_edit_confirmation_and_handover(self):
        self.start("0.3-draft")
        state = self.read()
        self.assertTrue(state["needs_respondent"])
        self.assertIsNone(state["question"])
        self.assertIn("Who is answering?", state["reply"]["text"])
        self.client = self.open()
        role = self.post("/respondent", respondent="helper", language_revision=1)
        self.assertEqual(role["question"]["id"], "chief_complaint")
        retry = self.post("/respondent", respondent="helper", language_revision=1)
        self.assertEqual(retry["question"]["revision"], role["question"]["revision"])

        answer = self.client.post(
            self.base + "/answers",
            headers=self.auth,
            files={"audio": ("fictional.wav", b"x", "audio/wav")},
            data={"question_id": "chief_complaint", "request_id": "voice"},
        )
        self.assertEqual(answer.status_code, 200, answer.text)
        pending = answer.json()["pending_answer"]
        self.assertEqual(pending["contributor"]["entered_by"], "helper")
        confirmed = self.post(
            f"/answers/{pending['id']}/confirm",
            revision=pending["revision"],
            request_id="voice-confirm",
            action="confirm",
        )
        self.assertEqual(confirmed["reply"]["text"], "When did this start?")
        store = SqliteStore(self.path)
        self.addCleanup(store.close)
        with store.transaction(self.session_id) as session:
            spoken = session.prompts[confirmed["reply"]["prompt_id"]]
            self.assertEqual(
                spoken["text"], "Thank you. I've saved that. When did this start?"
            )
            self.assertTrue(spoken["cache_key"].endswith(":saved"))
        next_question = self.skip("onset")["next_question"]
        self.assertEqual(next_question["id"], "pain_location_severity")
        entry = {
            "regions": ["left_knee", "lower_back"],
            "location_unknown": False,
            "severity": 6,
            "severity_unknown": False,
        }
        draft_request = dict(
            entry, request_id="pain1", question_revision=next_question["revision"]
        )
        self.assertEqual(
            self.client.post(self.base + "/pain", json=draft_request).status_code, 401
        )
        invalid = self.client.post(
            self.base + "/pain",
            headers=self.auth,
            json=dict(draft_request, severity=11),
        )
        self.assertEqual(invalid.status_code, 422)
        wrong_region = self.client.post(
            self.base + "/pain",
            headers=self.auth,
            json=dict(draft_request, regions=["unknown_part"]),
        )
        self.assertEqual(wrong_region.status_code, 422)
        draft = self.post("/pain", **draft_request)["pending_answer"]
        self.client = self.open()
        self.assertEqual(self.read()["pending_answer"]["pain_entry"], entry)
        self.assertEqual(
            self.read("/review")["answers"][2]["status"], "pending_confirmation"
        )
        self.post(
            f"/answers/{draft['id']}/confirm",
            revision=draft["revision"],
            request_id="edit",
            action="reject",
        )
        new_revision = self.read()["question"]["revision"]
        updated = self.post(
            "/pain",
            regions=[],
            location_unknown=False,
            severity=0,
            severity_unknown=False,
            request_id="pain2",
            question_revision=new_revision,
        )["pending_answer"]
        self.post(
            f"/answers/{updated['id']}/confirm",
            revision=updated["revision"],
            request_id="pain-confirm",
            action="confirm",
        )
        self.skip("past_medical_history")
        self.skip("medications")
        self.skip("allergies")

        patient = self.read("/review")
        staff = self.client.get(
            f"/admin/sessions/{self.session_id}/review",
            headers={"Authorization": "Bearer staff"},
        ).json()
        self.assertEqual(patient["respondent"], "helper")
        self.assertEqual(patient["summary_en"], staff["summary_en"])
        summary = self.post("/summary")["summary_en"]
        self.assertIn("Relayed and confirmed by helper", summary)
        self.assertIn("Pain severity: 0/10", summary)
        self.assertNotIn("6/10", summary)
        pain = staff["answers"][2]
        self.assertEqual(pain["fields"][0]["assertion"], "absent")
        self.assertEqual(pain["contributor"]["entered_by"], "helper")
        self.assertTrue(pain["needs_verification"])

    def test_old_interview_keeps_original_onset_successor(self):
        self.start()
        self.skip("chief_complaint")
        self.client = self.open()
        after = self.skip("onset")
        self.assertEqual(after["next_question"]["id"], "past_medical_history")
        self.assertEqual(after["progress"]["total"], 5)
        self.assertNotIn(
            "pain_location_severity",
            [a["question_id"] for a in self.read("/review")["answers"]],
        )
