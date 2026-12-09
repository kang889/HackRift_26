"""R1 + R2 together: R1's public API against R2's real service over local HTTP.

Only R2's models, decoder and Azure are fake (their own test harness).
"""

import os
import socket
import threading
import time
import unittest
from unittest.mock import patch

import uvicorn
from fastapi.testclient import TestClient

from app import ai
from app.inference.types import InferenceFailure
from app.main import create_app
from app.service.client import AiServiceClient, AiServiceError
from tests.test_ai_service import TOKEN, Harness, interpretation, wav_bytes


class R1WithR2Tests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"BACKEND_SHARED_SECRET": "proxy"})
        env.start()
        self.addCleanup(env.stop)
        self.r2 = Harness()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(self.r2.app, port=port, log_level="critical", lifespan="off")
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(setattr, server, "should_exit", True)
        deadline = time.monotonic() + 10
        while not server.started:
            self.assertLess(time.monotonic(), deadline, "R2 service did not start")
            time.sleep(0.02)
        client = AiServiceClient(f"http://127.0.0.1:{port}", TOKEN, backoff=0)
        self.client = client
        self.addCleanup(client.close)
        self.api = TestClient(
            create_app(**ai.services(client)), headers={"X-Backend-Secret": "proxy"}
        )
        made = self.api.post(
            "/sessions", json={"survey_id": "patient_history", "consent": True}
        ).json()
        self.base = f"/sessions/{made['session_id']}"
        self.auth = {"Authorization": f"Bearer {made['session_token']}"}

    def post(self, path, **kwargs):
        return self.api.post(self.base + path, headers=self.auth, **kwargs)

    def upload(self, request_id, question_id="chief_complaint"):
        return self.post(
            "/answers",
            files={"audio": ("a.wav", wav_bytes(), "audio/wav")},
            data={"question_id": question_id, "request_id": request_id},
        )

    def skip_to_allergies(self):
        while True:
            question = self.api.get(self.base, headers=self.auth).json()["question"]
            if question["id"] == "allergies":
                return
            body = {
                "question_revision": question["revision"],
                "request_id": f"skip-{question['id']}",
                "action": "skip",
            }
            self.post(f"/questions/{question['id']}/decision", json=body)

    def test_detect_answer_confirm_and_speak(self):
        found = self.post(
            "/detect-language",
            files={"audio": ("a.wav", wav_bytes(), "audio/wav")},
        ).json()
        self.assertEqual((found["language"], found["language_revision"]), ("zh", 0))
        confirmed = self.post("/confirm-language", json={"language": "zh"}).json()
        self.skip_to_allergies()
        self.r2.qwen.interpret.return_value = interpretation()

        draft = self.upload("1", "allergies").json()
        self.assertEqual(draft["status"], "pending_confirmation", draft)
        pending = draft["pending_answer"]
        self.assertIn("青霉素", pending["native_transcript"])
        # Confirmation wording is R2's back-translation in the patient's language.
        self.assertEqual(draft["reply"]["language"], "zh")
        fields = pending["provisional_interpretation"]["fields"]
        self.assertEqual(fields["allergen"]["value"], "penicillin")

        prompt = confirmed["question"]["reply"]["prompt_id"]
        state = self.api.get(self.base, headers=self.auth).json()
        audio = self.api.get(
            f"{self.base}/prompts/{state['reply']['prompt_id']}/audio",
            headers=self.auth,
        )
        self.assertEqual(audio.headers["content-type"], "audio/mpeg", prompt)

        saved = self.post(
            f"/answers/{pending['id']}/confirm",
            json={"revision": 1, "request_id": "2", "action": "confirm"},
        ).json()
        self.assertEqual(saved["status"], "saved")

    def test_confirmation_is_back_translated_inside_the_answer_call(self):
        self.post("/confirm-language", json={"language": "zh"})
        self.skip_to_allergies()
        self.r2.qwen.interpret.return_value = interpretation()
        # No separate /v1/translate round trip may be needed for the reply.
        with patch.object(
            self.client, "translate", side_effect=AssertionError("extra call")
        ):
            draft = self.upload("1", "allergies").json()
        self.assertEqual(draft["status"], "pending_confirmation", draft)
        self.assertEqual(draft["reply"]["language"], "zh")
        self.assertEqual(draft["reply"]["text"], "你报告了对青霉素过敏。是这样吗？")
        english = self.r2.translator.to_native.call_args.args[0]
        self.assertIn("penicillin", english)
        self.assertEqual(self.r2.translator.to_native.call_args.args[1], "zh")

    def test_service_without_confirmation_support_still_answers(self):
        # Regression: an older deployment refused body.confirmation with 422,
        # so every non-English answer failed.
        self.post("/confirm-language", json={"language": "zh"})
        self.skip_to_allergies()
        self.r2.qwen.interpret.return_value = interpretation()
        real = self.client.infer_answer
        calls = []

        def old_service(*args, confirmation=None, **kwargs):
            calls.append(confirmation)
            if confirmation is not None:
                body = {
                    "error": {
                        "code": "invalid_request",
                        "fields": ["body.confirmation"],
                    }
                }
                raise AiServiceError(
                    422, "invalid_request", "request", False, "r", body
                )
            return real(*args, **kwargs)

        with patch.object(self.client, "infer_answer", side_effect=old_service):
            draft = self.upload("1", "allergies").json()
        self.assertEqual(draft["status"], "pending_confirmation", draft)
        self.assertEqual(draft["reply"]["language"], "zh")
        self.assertIn("青霉素", draft["pending_answer"]["native_transcript"])
        self.assertIsNotNone(calls[0])
        self.assertIsNone(calls[1])

    def test_back_translation_failure_in_answer_call_falls_back_to_r1(self):
        self.post("/confirm-language", json={"language": "zh"})
        self.skip_to_allergies()
        self.r2.qwen.interpret.return_value = interpretation()
        self.r2.translator.to_native.side_effect = [
            InferenceFailure("translator", "translator_timeout"),  # In the call.
            self.r2.translator.to_native.return_value,  # R1's own retry.
        ]
        draft = self.upload("1", "allergies").json()
        self.assertEqual(draft["status"], "pending_confirmation", draft)
        self.assertEqual(draft["reply"]["language"], "zh")
        self.assertEqual(self.r2.translator.to_native.call_count, 2)

    def test_translator_failure_keeps_transcript_and_saves_nothing(self):
        self.post("/confirm-language", json={"language": "zh"})
        self.r2.translator.to_english.side_effect = InferenceFailure(
            "translator", "translator_timeout"
        )
        draft = self.upload("1").json()
        pending = draft["pending_answer"]
        self.assertIn("青霉素", pending["native_transcript"], draft)
        self.assertEqual(draft["progress"]["answered"], 0)
        refused = self.post(
            f"/answers/{pending['id']}/confirm",
            json={"revision": 1, "request_id": "2", "action": "confirm"},
        )
        self.assertEqual(refused.json()["error"], "nothing_to_confirm")

    def test_service_down_is_503_and_does_not_advance(self):
        self.post("/confirm-language", json={"language": "zh"})
        self.r2.whisper.transcribe.side_effect = InferenceFailure(
            "whisper", "whisper_worker_unavailable"
        )
        response = self.upload("1")
        self.assertEqual(response.status_code, 503, response.text)
        state = self.api.get(self.base, headers=self.auth).json()
        self.assertEqual(state["progress"]["answered"], 0)


if __name__ == "__main__":
    unittest.main()
