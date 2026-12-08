"""Public conversation wiring with mocked inference, translation and speech."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.inference.types import InferenceFailure, InterpretationResult, PipelineResult
from app.main import create_app
from app.sessions import MemoryStore
from app.survey import load_survey


class MultilingualConversationTests(unittest.TestCase):
    def conversation(self, language, *, translation_fails=False):
        survey = load_survey()
        native_confirmation = survey.message("confirm", language)[0].format(
            answer="fictional translated interpretation"
        )
        translator = SimpleNamespace(
            to_native=Mock(return_value=SimpleNamespace(text=native_confirmation))
        )
        if translation_fails:
            translator.to_native.side_effect = InferenceFailure(
                "translator", "translator_timeout"
            )
        interpretation = InterpretationResult(
            {
                "main_concern": {
                    "value": "headache",
                    "evidence": "headache",
                    "assertion": "present",
                }
            },
            {"explicit": False, "evidence": ""},
            (),
            0,
        )
        inference = SimpleNamespace(
            translator=translator,
            process=Mock(
                return_value=PipelineResult(
                    "provisional",
                    "fictional",
                    1,
                    "chief_complaint",
                    language,
                    "fictional native transcript",
                    "I have a headache",
                    interpretation,
                )
            ),
        )
        speech = SimpleNamespace(
            synthesize=Mock(
                return_value=SimpleNamespace(
                    audio=b"ID3-fictional-audio", content_type="audio/mpeg"
                )
            )
        )
        with patch.dict(os.environ, {"BACKEND_SHARED_SECRET": "fictional-proxy"}):
            client = TestClient(
                create_app(
                    inference=inference,
                    tts=speech,
                    store=MemoryStore(),
                    survey=survey,
                    preprocessor=SimpleNamespace(normalize=lambda data, mime: data),
                ),
                headers={"X-Backend-Secret": "fictional-proxy"},
            )
            self.addCleanup(client.close)
            made = client.post(
                "/sessions",
                json={
                    "survey_id": "patient_history",
                    "consent": True,
                },
            ).json()
            base = f"/sessions/{made['session_id']}"
            auth = {"Authorization": f"Bearer {made['session_token']}"}
            question = client.post(
                base + "/confirm-language", headers=auth, json={"language": language}
            ).json()["question"]
            self.assertEqual(question["reply"]["language"], language)
            audio = client.get(
                f"{base}/prompts/{question['reply']['prompt_id']}/audio", headers=auth
            )
            self.assertEqual(audio.status_code, 200)
            self.assertEqual(speech.synthesize.call_args.args[1], language)
            response = client.post(
                base + "/answers",
                headers=auth,
                files={"audio": ("fictional.wav", b"fictional", "audio/wav")},
                data={"question_id": question["id"], "request_id": "fictional-answer"},
            )
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(body["status"], "pending_confirmation")
            self.assertEqual(body["progress"]["answered"], 0)
            self.assertEqual(inference.process.call_args.args[1].language, language)
            translated_input = translator.to_native.call_args.args[0]
            self.assertEqual(translator.to_native.call_args.args[1], language)
            self.assertEqual(
                translated_input,
                survey.message("confirm", "en")[0].format(
                    answer="Main concern: headache"
                ),
            )
            expected_language = "en" if translation_fails else language
            self.assertEqual(body["reply"]["language"], expected_language)
            self.assertEqual(
                body["pending_answer"]["confirmation_text"],
                translated_input if translation_fails else native_confirmation,
            )
            audio = client.get(
                f"{base}/prompts/{body['reply']['prompt_id']}/audio", headers=auth
            )
            self.assertEqual(audio.status_code, 200)
            self.assertEqual(speech.synthesize.call_args.args[1], expected_language)

    def test_three_languages_use_native_questions_and_spoken_confirmations(self):
        for language in ("bn", "tl", "id"):
            with self.subTest(language=language):
                self.conversation(language)

    def test_translation_failure_cannot_label_english_confirmation_as_native(self):
        self.conversation("bn", translation_fails=True)
