"""Private handover reads real persisted records, with no AI or cloud calls."""

import copy
import json
import os
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.demo import services
from app.inference.types import InferenceFailure
from app.main import create_app
from app.repository import SqliteStore
from app.review import build_review
from app.sessions import Session
from app.survey import load_survey


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"BACKEND_SHARED_SECRET": "proxy"})
        self.env.start()
        self.addCleanup(self.env.stop)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "sessions.db"

    def client(self, helper_translator=None):
        store = SqliteStore(self.path)
        self.addCleanup(store.close)
        return TestClient(
            create_app(store=store, helper_translator=helper_translator, **services()),
            headers={"X-Backend-Secret": "proxy"},
        )

    def new_session(self, client):
        made = client.post(
            "/sessions", json={"survey_id": "patient_history", "consent": True}
        ).json()
        return f"/sessions/{made['session_id']}", {
            "Authorization": f"Bearer {made['session_token']}"
        }

    def test_requires_matching_patient_token_and_proxy(self):
        client = self.client()
        base, auth = self.new_session(client)
        other, _ = self.new_session(client)
        self.assertEqual(client.get(f"{base}/review").status_code, 401)
        self.assertEqual(client.get(f"{other}/review", headers=auth).status_code, 401)
        self.assertEqual(
            client.get(
                f"{base}/review", headers={**auth, "X-Backend-Secret": "wrong"}
            ).status_code,
            401,
        )
        response = client.get(f"{base}/review", headers=auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertTrue(
            all(q["status"] == "not_asked" for q in response.json()["answers"])
        )
        text = response.text
        for forbidden in (
            "token_hash",
            "session_token",
            "requests",
            "prompts",
            "Bearer",
        ):
            self.assertNotIn(forbidden, text)

    def test_draft_confirm_restart_and_complete_are_separate(self):
        client = self.client()
        base, auth = self.new_session(client)
        client.post(f"{base}/confirm-language", json={"language": "en"}, headers=auth)
        pending = client.post(
            f"{base}/answers",
            headers=auth,
            files={"audio": ("demo.webm", b"x", "audio/webm")},
            data={"question_id": "chief_complaint", "request_id": "draft"},
        ).json()["pending_answer"]
        review = client.get(f"{base}/review", headers=auth).json()
        self.assertEqual(review["answers"][0]["status"], "pending_confirmation")
        self.assertNotIn("Patient confirmed:", review["summary_en"])
        self.assertEqual(
            client.get(base, headers=auth).json()["progress"]["answered"], 0
        )
        client.post(
            f"{base}/answers/{pending['id']}/confirm",
            headers=auth,
            json={
                "revision": pending["revision"],
                "request_id": "accept",
                "action": "confirm",
            },
        )
        client = self.client()  # New application, same persisted database.
        review = client.get(f"{base}/review", headers=auth).json()
        self.assertEqual(review["answers"][0]["status"], "patient_confirmed")
        summary = review["summary_en"]
        self.assertIn(
            f"revision {pending['revision']}, answer {pending['id']}", summary
        )
        self.assertEqual(review["answers"][0]["verification"], "not_reviewed")
        self.assertEqual(review["answers"][1]["status"], "not_answered")
        for action in ("skip", "decline", "unresolved", "skip"):
            question = client.get(base, headers=auth).json()["question"]
            response = client.post(
                f"{base}/questions/{question['id']}/decision",
                headers=auth,
                json={
                    "question_revision": question["revision"],
                    "request_id": question["id"],
                    "action": action,
                },
            )
            self.assertEqual(response.status_code, 200)
        review = client.get(f"{base}/review", headers=auth).json()
        self.assertEqual(review["status"], "complete")
        self.assertEqual(
            [a["status"] for a in review["answers"]],
            ["patient_confirmed", "skipped", "declined", "unresolved", "skipped"],
        )
        self.assertIn("Patient confirmed:", review["summary_en"])

    def test_stopped_partial_session_remains_reviewable(self):
        client = self.client()
        base, auth = self.new_session(client)
        client.post(f"{base}/confirm-language", json={"language": "en"}, headers=auth)
        client.post(
            f"{base}/answers",
            headers=auth,
            files={"audio": ("demo.webm", b"x", "audio/webm")},
            data={"question_id": "chief_complaint", "request_id": "draft"},
        )
        client.post(f"{base}/stop", headers=auth)
        review = self.client().get(f"{base}/review", headers=auth).json()
        self.assertEqual(review["status"], "stopped")
        self.assertEqual(review["answers"][0]["status"], "pending_confirmation")

    def test_disputed_helper_translation_survives_restart_and_replay(self):
        cases_file = (
            Path(__file__).resolve().parents[1] / "integration/r5/scenarios.json"
        )
        cases = {c["id"]: c for c in json.loads(cases_file.read_text("utf-8"))["cases"]}
        patient, helper = cases["id_patient_no_medicine"], cases["id_helper_report"]
        translator = Mock()
        translator.to_english.return_value = SimpleNamespace(
            text=helper["english_meaning"]
        )
        client = self.client(translator)
        base, auth = self.new_session(client)
        # A saved patient revision and an independently recorded caregiver observation.
        store = SqliteStore(self.path)
        self.addCleanup(store.close)
        with store.transaction(base.rsplit("/", 1)[1]) as session:
            session.answers["medications"] = {
                "status": "patient_confirmed",
                "contributor": patient["contributor"],
                "value": patient["expected"]["fields"],
                "pending_id": "fictional-draft",
                "revision": 2,
                "needs_paramedic_verification": True,
            }
        body = {
            "request_id": "helper-report",
            "relationship": "caregiver",
            "source_kind": "observation",
            "source_language": helper["language"],
            "native_text": helper["transcript"],
            "disputed": True,
        }
        for _ in range(2):
            response = client.post(
                base + "/questions/medications/accounts", headers=auth, json=body
            )
            self.assertEqual(response.status_code, 200)
        translator.to_english.assert_called_once_with(
            helper["transcript"], helper["language"]
        )
        review = self.client().get(base + "/review", headers=auth).json()
        summary = review["summary_en"]
        self.assertIn("Medicine name: none reported", summary)
        self.assertIn("patient-reported, entered by caregiver", summary)
        self.assertIn("medications, revision 2, answer fictional-draft", summary)
        self.assertIn(
            f'Caregiver observation: "{helper["english_meaning"]}" (AI translation)',
            summary,
        )
        self.assertIn("Disputed account", summary)
        medication = next(
            q for q in review["answers"] if q["question_id"] == "medications"
        )
        self.assertEqual(
            medication["helper_accounts"][0]["native_text"], helper["transcript"]
        )

    def test_translation_failure_keeps_the_original_as_an_untranslated_account(self):
        translator = Mock()
        translator.to_english.side_effect = InferenceFailure(
            "translator", "unavailable"
        )
        client = self.client(translator)
        base, auth = self.new_session(client)
        result = client.post(
            base + "/questions/medications/accounts",
            headers=auth,
            json={
                "request_id": "observation",
                "relationship": "friend",
                "source_kind": "observation",
                "source_language": "id",
                "native_text": "Saya tidak tahu.",
            },
        )
        self.assertEqual(result.status_code, 200)
        summary = client.get(base + "/review", headers=auth).json()["summary_en"]
        self.assertIn(
            'Friend observation (id, translation unavailable): "Saya tidak tahu."',
            summary,
        )
        self.assertNotIn("Patient confirmed:", summary)

    def test_assertions_uncertainty_medication_fields_and_helper_provenance(self):
        survey = load_survey()
        session = Session(
            "fictional", "private-hash", survey.id, survey.version, language="en"
        )
        medication = next(q for q in survey.questions if q.id == "medications")
        assertions = ["present", "unknown", "insufficient_detail", "absent"]
        fields = {
            spec.name: {
                "assertion": assertions[i % 4],
                "value": "tablets" if i == 0 else None,
                "evidence": "maybe tablets",
            }
            for i, spec in enumerate(medication.fields)
        }
        session.answers["medications"] = {
            "status": "patient_confirmed",
            "value": fields,
            "unconfirmed_draft": None,
            "uncertainty": {"explicit": True, "evidence": "maybe"},
            "validation_issues": [],
            "paramedic_verification_status": "not_reviewed",
            "needs_paramedic_verification": True,
            "contributor": {
                "source": "patient",
                "entered_by": "patient",
                "relationship": None,
                "token": "must-not-leak",
            },
        }
        session.helper_accounts["medications"] = [
            {
                "relationship": "friend",
                "native_text": "I am not sure",
                "disputed": True,
                "token": "must-not-leak",
            }
        ]
        session.requests = {"private": "must-not-leak"}
        before = copy.deepcopy(asdict(session))
        result = build_review(session, survey)
        record = next(a for a in result["answers"] if a["question_id"] == "medications")
        self.assertEqual(
            [f["name"] for f in record["fields"]], [f.name for f in medication.fields]
        )
        self.assertEqual(
            [f["assertion"] for f in record["fields"]],
            [fields[f.name]["assertion"] for f in medication.fields],
        )
        self.assertTrue(record["uncertainty"]["explicit"])
        self.assertTrue(record["helper_accounts"][0]["disputed"])
        self.assertNotIn("must-not-leak", json.dumps(result))
        self.assertEqual(asdict(session), before)

    def test_incomplete_draft_is_not_presented_as_confirmed(self):
        survey = load_survey()
        session = Session("fictional", "hash", survey.id, survey.version, language="en")
        session.partial = {
            "fields": {
                "main_concern": {
                    "assertion": "unknown",
                    "value": None,
                    "evidence": "not sure",
                }
            },
            "native": "not sure",
            "english": "not sure",
            "issues": [],
        }
        review = build_review(session, survey)
        self.assertEqual(review["answers"][0]["status"], "incomplete")
        self.assertEqual(review["answers"][0]["fields"][0]["assertion"], "unknown")
        self.assertIn("Incomplete draft, awaiting clarification", review["summary_en"])
        self.assertIn("patient does not know", review["summary_en"])
        self.assertNotIn("Patient confirmed:", review["summary_en"])
