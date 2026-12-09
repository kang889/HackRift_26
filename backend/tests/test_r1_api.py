"""R1 contract tests with mocked inference, TTS and audio decoding."""

import os
import unittest
from itertools import count
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.inference.types import InferenceFailure, InterpretationResult, PipelineResult
from app.main import create_app
from app.sessions import MemoryStore
from app.survey import merge_fields


def present(value):
    return {"value": value, "evidence": value, "assertion": "present"}


MISSING = {"value": None, "evidence": "", "assertion": "insufficient_detail"}
UNKNOWN = {"value": None, "evidence": "not sure", "assertion": "unknown"}


class FakeInference:
    """Queue of (fields, issues); None fields means the model returned nothing."""

    def __init__(self):
        self.queue = []
        self.during = None

    def process(self, audio, session, question):
        if self.during:
            self.during()
        fields, issues = self.queue.pop(0)
        if fields is None:
            return PipelineResult(
                "error",
                session.session_id,
                session.revision,
                question.question_id,
                "en",
            )
        full = {f.name: fields.get(f.name, MISSING) for f in question.fields}
        return PipelineResult(
            "provisional",
            session.session_id,
            session.revision,
            question.question_id,
            session.language,
            "native words",
            "english words",
            InterpretationResult(full, {"explicit": False, "evidence": ""}, issues, 0),
        )


class FakeTts:
    def synthesize(self, text, language, kind, *, prompt_id=None):
        if language == "ta":
            raise InferenceFailure("tts", "tts_failed")
        return SimpleNamespace(audio=b"mp3", content_type="audio/mpeg")


class R1Tests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ, {"BACKEND_SHARED_SECRET": "proxy", "ADMIN_TOKEN": "admin"}
        )
        env.start()
        self.addCleanup(env.stop)
        self.ai = FakeInference()
        self.store = MemoryStore()
        preprocessor = SimpleNamespace(normalize=lambda data, mime: data)
        app = create_app(
            inference=self.ai,
            preprocessor=preprocessor,
            tts=FakeTts(),
            store=self.store,
        )
        self.client = TestClient(app, headers={"X-Backend-Secret": "proxy"})
        self.ids = count()
        self.sid, self.auth = self.new_session()

    # --- helpers ---

    def rid(self):
        return f"req-{next(self.ids)}"

    def new_session(self):
        body = {"survey_id": "patient_history", "consent": True}
        made = self.client.post("/sessions", json=body).json()
        return made["session_id"], {"Authorization": f"Bearer {made['session_token']}"}

    def post(self, path, **kwargs):
        return self.client.post(
            f"/sessions/{self.sid}{path}", headers=self.auth, **kwargs
        )

    def state(self):
        return self.client.get(f"/sessions/{self.sid}", headers=self.auth).json()

    def start(self):
        response = self.post("/confirm-language", json={"language": "en"})
        self.assertEqual(response.status_code, 200, response.text)

    def record(self, fields=None, issues=(), request_id=None, **extra):
        self.ai.queue.append((fields, issues))
        question = self.state()["question"]
        return self.post(
            "/answers",
            files={"audio": ("a.wav", b"sound", "audio/wav")},
            data={
                "question_id": question["id"],
                "request_id": request_id or self.rid(),
                **extra,
            },
        )

    def pending(self):
        return self.record({"main_concern": present("headache")}).json()

    def decide(self, draft, action, request_id=None):
        pending = draft["pending_answer"]
        return self.post(
            f"/answers/{pending['id']}/confirm",
            json={
                "revision": pending["revision"],
                "request_id": request_id or self.rid(),
                "action": action,
            },
        )

    def saved(self):
        with self.store.transaction(self.sid) as s:
            return s.answers

    # --- language and drafts ---

    def test_no_consent_no_session_and_no_answer_before_language(self):
        body = {"survey_id": "patient_history", "consent": False}
        self.assertEqual(self.client.post("/sessions", json=body).status_code, 422)
        response = self.post(
            "/answers",
            files={"audio": ("a.wav", b"x", "audio/wav")},
            data={"question_id": "chief_complaint", "request_id": "r"},
        )
        self.assertEqual(response.json()["error"], "language_not_confirmed")

    def test_draft_is_not_saved_until_confirmed(self):
        self.start()
        draft = self.pending()
        self.assertEqual(draft["status"], "pending_confirmation")
        self.assertIsNone(draft["next_question"])
        self.assertEqual(draft["progress"]["answered"], 0)
        self.assertEqual(self.saved(), {})
        self.assertEqual(self.state()["pending_answer"], draft["pending_answer"])

        done = self.decide(draft, "confirm", "yes").json()
        self.assertEqual(done["status"], "saved")
        self.assertEqual(done["next_question"]["id"], "onset")
        self.assertEqual(self.saved()["chief_complaint"]["status"], "patient_confirmed")
        # Duplicate request replays and never advances twice.
        self.assertEqual(self.decide(draft, "confirm", "yes").json(), done)
        self.assertEqual(self.state()["progress"]["answered"], 1)
        self.assertEqual(self.decide(draft, "confirm").status_code, 409)
        self.assertEqual(self.decide(draft, "skip", "yes").status_code, 409)

    def test_reject_keeps_question_and_saves_nothing(self):
        self.start()
        draft = self.pending()
        self.assertEqual(self.decide(draft, "reject").json()["status"], "rejected")
        self.assertEqual(self.saved(), {})
        self.assertEqual(self.state()["question"]["id"], "chief_complaint")
        self.assertEqual(self.decide(draft, "confirm").status_code, 409)

    def test_unsure_skip_decline_unresolved_stay_distinct(self):
        self.start()
        states = []
        for action in ("unsure", "skip", "decline", "unresolved"):
            question = self.state()["question"]["id"]
            field = {"chief_complaint": "main_concern", "onset": "onset_time"}.get(
                question,
                "conditions"
                if question == "past_medical_history"
                else "medication_name",
            )
            draft = self.record({field: present("something")}).json()
            result = self.decide(draft, action).json()
            record = self.saved()[question]
            self.assertIsNone(record["value"])
            self.assertIsNone(record["answer_en"])
            states.append((result["status"], record["status"]))
        self.assertEqual(
            states,
            [
                ("unresolved", "unsure"),
                ("saved", "skipped"),
                ("saved", "declined"),
                ("unresolved", "unresolved"),
            ],
        )
        self.assertIsNone(self.saved()["onset"]["transcript"])

    def test_skip_before_recording_checks_question_revision(self):
        self.start()
        question = self.state()["question"]
        body = {"question_revision": 999, "request_id": "a", "action": "skip"}
        path = f"/questions/{question['id']}/decision"
        self.assertEqual(self.post(path, json=body).status_code, 409)
        body = {**body, "question_revision": question["revision"], "request_id": "b"}
        self.assertEqual(self.post(path, json=body).json()["answer_state"], "skipped")
        self.assertEqual(self.post(path, json=body).status_code, 200)
        self.assertEqual(self.state()["progress"]["answered"], 1)

    # --- validation and clarification ---

    def test_one_clarification_then_confirmation_with_merged_facts(self):
        self.start()
        for _ in range(3):  # Move to the medications question.
            self.decide(self.pending_for_current(), "confirm")
        first = self.record({"medication_class": present("tablets")}).json()
        self.assertEqual(first["status"], "clarify")
        self.assertIsNone(first["pending_answer"])
        second = self.record({"frequency": present("every morning")}).json()
        self.assertEqual(second["status"], "pending_confirmation")
        pending = second["pending_answer"]
        fields = pending["provisional_interpretation"]["fields"]
        self.assertEqual(fields["medication_class"]["value"], "tablets")
        self.assertEqual(fields["frequency"]["value"], "every morning")
        self.assertIsNone(fields["dosage"]["value"])
        self.assertIn("medication_name:missing", pending["validation_issues"])

    def pending_for_current(self):
        name = {
            "chief_complaint": "main_concern",
            "onset": "onset_time",
            "past_medical_history": "conditions",
        }[self.state()["question"]["id"]]
        return self.record({name: present("x")}).json()

    def test_contradiction_is_flagged_not_hidden(self):
        merged, issues = merge_fields(
            {"allergen": present("penicillin")}, {"allergen": present("aspirin")}
        )
        self.assertEqual(issues, ["allergen:conflicting_answers"])
        self.assertEqual(merged["allergen"]["value"], "aspirin")

    def test_explicit_unknown_is_not_asked_again(self):
        self.start()
        draft = self.record({"main_concern": UNKNOWN}).json()
        self.assertEqual(draft["status"], "pending_confirmation")

    def test_flagged_candidate_cannot_become_a_confirmed_fact(self):
        self.start()
        draft = self.record(
            {"main_concern": present("invented")},
            ("main_concern:value_not_supported_without_reinterpretation",),
        ).json()
        self.assertEqual(self.decide(draft, "confirm").json()["status"], "unresolved")
        self.assertIsNone(self.saved()["chief_complaint"]["value"])

    def test_correction_makes_new_revision_and_stales_the_old_one(self):
        self.start()
        draft = self.pending()
        pending = draft["pending_answer"]
        path = f"/answers/{pending['id']}/corrections"
        body = {
            "revision": 1,
            "request_id": "fix",
            "structured_correction": {
                "main_concern": {"value": "stomach ache", "assertion": "present"}
            },
        }
        fixed = self.post(path, json=body).json()
        self.assertEqual(fixed["pending_answer"]["revision"], 2)
        self.assertIn("stomach ache", fixed["pending_answer"]["confirmation_text"])
        self.assertEqual(self.saved(), {})
        self.assertEqual(self.decide(draft, "confirm").status_code, 409)
        bad = {**body, "revision": 2, "request_id": "bad"}
        bad["structured_correction"] = {"nope": {"value": "x", "assertion": "present"}}
        self.assertEqual(self.post(path, json=bad).status_code, 422)

    # --- typed answers ---

    def typed(self, text, request_id=None, revision=None, question=None):
        question = question or self.state()["question"]
        return self.post(
            f"/questions/{question['id']}/text",
            json={
                "question_revision": (
                    question["revision"] if revision is None else revision
                ),
                "request_id": request_id or self.rid(),
                "native_text": text,
            },
        )

    def fake_text_models(self, fields):
        seen = []

        def to_english(text, language):
            seen.append((text, language))
            return SimpleNamespace(text=f"EN {text}")

        def interpret(english, context):
            full = {f.name: fields.get(f.name, MISSING) for f in context.fields}
            return InterpretationResult(
                full, {"explicit": False, "evidence": ""}, (), 0
            )

        self.ai.translator = SimpleNamespace(
            to_english=to_english,
            to_native=lambda text, lang: SimpleNamespace(text=f"[{lang}] {text}"),
        )
        self.ai.qwen = SimpleNamespace(interpret=interpret)
        return seen

    def test_typed_answer_is_a_draft_until_confirmed(self):
        self.post("/confirm-language", json={"language": "zh"})
        seen = self.fake_text_models({"main_concern": present("headache")})
        question = self.state()["question"]
        draft = self.typed("  头痛  ", request_id="t1", question=question).json()
        self.assertEqual(draft["status"], "pending_confirmation", draft)
        pending = draft["pending_answer"]
        self.assertEqual(pending["native_transcript"], "头痛")
        self.assertEqual(pending["english_translation"], "EN 头痛")
        self.assertEqual(seen, [("头痛", "zh")])
        self.assertEqual(self.saved(), {})
        # The same request replays instead of running the models again.
        replay = self.typed("头痛", request_id="t1", question=question).json()
        self.assertEqual(replay, draft)
        self.assertEqual(len(seen), 1)
        self.assertEqual(self.decide(draft, "confirm").json()["status"], "saved")
        self.assertEqual(self.saved()["chief_complaint"]["status"], "patient_confirmed")

    def test_typed_answer_rejects_stale_blank_and_pending(self):
        self.start()
        self.fake_text_models({"main_concern": present("headache")})
        self.assertEqual(self.typed("cough", revision=999).status_code, 409)
        self.assertEqual(self.typed("   ").status_code, 422)
        question = self.state()["question"]
        self.typed("cough", question=question)
        # A draft is now waiting for confirmation; typing again must use Type.
        self.assertEqual(self.typed("again", question=question).status_code, 409)

    def test_typed_answer_can_trigger_one_clarification(self):
        self.start()
        for _ in range(3):  # Move to the medications question.
            self.decide(self.pending_for_current(), "confirm")
        self.fake_text_models({"medication_class": present("tablets")})
        self.assertEqual(self.typed("some tablets").json()["status"], "clarify")

    def test_typed_answer_keeps_text_when_interpretation_fails(self):
        self.start()
        self.fake_text_models({})

        def broken(english, context):
            raise InferenceFailure("qwen", "qwen_timeout")

        self.ai.qwen = SimpleNamespace(interpret=broken)
        draft = self.typed("chest pain").json()
        self.assertEqual(draft["status"], "pending_confirmation", draft)
        pending = draft["pending_answer"]
        self.assertEqual(pending["native_transcript"], "chest pain")
        self.assertIn("interpretation:qwen_timeout", pending["validation_issues"])

    def test_rerecording_needs_the_current_revision(self):
        self.start()
        pending = self.pending()["pending_answer"]
        again = {"main_concern": present("cough")}
        self.assertEqual(self.record(again).status_code, 409)
        self.ai.queue.clear()
        new = self.record(again, pending_id=pending["id"], revision="1").json()
        self.assertEqual(new["pending_answer"]["revision"], 2)

    def test_retry_is_capped_and_never_advances(self):
        self.start()
        statuses = [self.record().json()["status"] for _ in range(3)]
        self.assertEqual(statuses, ["retry", "retry", "unresolved"])
        self.assertEqual(self.state()["progress"]["answered"], 0)

    def test_duplicate_upload_replays(self):
        self.start()
        first = self.record({"main_concern": present("a")}, request_id="same").json()
        second = self.record({"main_concern": present("b")}, request_id="same").json()
        self.assertEqual(first, second)

    def test_failed_write_does_not_advance(self):
        self.start()
        draft = self.pending()
        with patch("app.sessions.Engine._remember", side_effect=OSError):
            with self.assertRaises(OSError):
                self.decide(draft, "confirm")
        self.assertEqual(self.saved(), {})
        self.assertEqual(self.state()["progress"]["answered"], 0)

    # --- stop, completion, language change ---

    def test_stop_during_inference_wins(self):
        self.start()
        self.ai.during = lambda: self.post("/stop")
        response = self.record({"main_concern": present("late")})
        self.assertEqual(response.json()["error"], "session_stopped")
        self.assertEqual(self.state()["status"], "stopped")
        self.assertEqual(self.saved(), {})

    def test_summary_only_after_completion(self):
        self.start()
        self.assertEqual(self.post("/summary").status_code, 409)
        while question := self.state()["question"]:
            self.post(
                f"/questions/{question['id']}/decision",
                json={
                    "question_revision": question["revision"],
                    "request_id": self.rid(),
                    "action": "skip",
                },
            )
        self.assertEqual(self.state()["status"], "complete")
        self.assertIn("SKIPPED by patient", self.post("/summary").json()["summary_en"])

    def test_language_change_drops_the_old_draft(self):
        self.start()
        draft = self.pending()
        body = {"language": "zh", "source": "manual", "expected_language_revision": 1}
        self.assertEqual(self.post("/confirm-language", json=body).status_code, 200)
        self.assertEqual(self.decide(draft, "confirm").status_code, 409)
        self.assertEqual(self.post("/confirm-language", json=body).status_code, 409)

    # --- security ---

    def test_authorisation(self):
        other_sid, other_auth = self.new_session()
        url = f"/sessions/{self.sid}"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.get(url, headers=other_auth).status_code, 401)
        wrong = {**self.auth, "X-Backend-Secret": "no"}
        self.assertEqual(self.client.get(url, headers=wrong).status_code, 401)
        self.assertEqual(self.client.get("/admin/responses").status_code, 401)
        listed = self.client.get(
            "/admin/responses", headers={"Authorization": "Bearer admin"}
        )
        self.assertEqual(listed.status_code, 200)
        self.assertNotIn("token_hash", listed.text)
        with patch.dict(os.environ, {"BACKEND_SHARED_SECRET": ""}):
            self.assertEqual(self.client.get(url, headers=self.auth).status_code, 503)

    def test_only_server_prompts_are_spoken(self):
        self.start()
        prompt = self.state()["question"]["reply"]["prompt_id"]
        url = f"/sessions/{self.sid}/prompts/{prompt}/audio"
        self.assertEqual(self.client.get(url, headers=self.auth).content, b"mp3")
        url = f"/sessions/{self.sid}/prompts/anything/audio"
        self.assertEqual(self.client.get(url, headers=self.auth).status_code, 404)

    def test_oversized_upload(self):
        self.start()
        response = self.post(
            "/answers",
            files={"audio": ("a.wav", b"x" * 3_100_000, "audio/wav")},
            data={"question_id": "chief_complaint", "request_id": "big"},
        )
        self.assertEqual(response.status_code, 413)


if __name__ == "__main__":
    unittest.main()
