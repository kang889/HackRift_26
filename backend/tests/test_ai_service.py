"""R2-07 internal AI service: auth, bounds, contracts and mocked teammate deps.

No network, Modal, models or credentials. The ASGI app is driven directly by a
small stdlib harness; GPU work goes through the real GpuInferenceLogic and
ProvisionalInferenceService with mocked model adapters.
"""

import asyncio
import base64
import io
import json
import math
import pickle
import struct
import unittest
import wave
from pathlib import Path
from typing import get_args
from unittest.mock import Mock, patch

from app.audio import AudioError, NormalizedAudio
from app.inference.pipeline import ProvisionalInferenceService
from app.inference.runtime import CachedInferenceRuntime
from app.inference.tts import SpeechAudio
from app.inference.types import (
    InferenceFailure,
    InterpretationResult,
    TextResult,
    TranslationResult,
)
from app.language_id import SUPPORTED_LANGUAGES, LanguageIdUnavailable
from app.service import schemas
from app.service.api import ServiceSettings, create_app, openapi_json
from app.service.backends import CpuBackends, GpuInferenceLogic, unwrap
from app.service.errors import inference_status, is_retryable

TOKEN = "fictional-test-token"
INTEGRATION = Path(__file__).resolve().parents[1] / "integration" / "r2"
PATIENT_TEXT = "我对青霉素过敏"

# Oscillating test signal, not speech. DC-only PCM is correctly rejected by LID.
PCM = b"".join(
    struct.pack("<h", round(4096 * math.sin(math.tau * 220 * i / 16000)))
    for i in range(16000)
)


def wav_bytes():
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(PCM)
    return stream.getvalue()


AUDIO = NormalizedAudio(wav_bytes(), PCM, 1.0, -21.07)
AUDIO_B64 = base64.b64encode(wav_bytes()).decode()
SESSION = {"session_id": "fictional-session", "language": "zh", "language_revision": 1}
QUESTION = {
    "question_id": "allergies",
    "question_revision": 3,
    "text": "What medicine are you allergic to and what reaction occurs?",
    "fields": [
        {
            "name": "allergen",
            "description": "Reported drug allergen",
            "role": "allergen",
        },
        {"name": "reaction", "description": "Reported reaction", "role": "reaction"},
    ],
}


def interpretation(issues=()):
    return InterpretationResult(
        {
            "allergen": {
                "value": "penicillin",
                "evidence": "allergic to penicillin",
                "assertion": "present",
            },
            "reaction": {
                "value": "a rash",
                "evidence": "I get a rash",
                "assertion": "present",
            },
        },
        {"explicit": False, "evidence": ""},
        tuple(issues),
        1.8,
        {"model": "qwen3-4b-instruct-2507-q8_0"},
    )


class FakeRuntime:
    """Stands in for CachedInferenceRuntime; no processes or weights."""

    def __init__(self, service, *, fail=None):
        self.service, self.fail = service, fail
        self.alive = False
        self.startup_metadata = {"seconds": 15.4, "qwen_model_id": "fictional"}

    def start(self):
        if self.fail:
            raise InferenceFailure("runtime", self.fail)
        self.alive = True
        return self

    def healthy(self):
        return self.alive

    def close(self):
        self.alive = False


class FakeGpu:
    """Mirrors the deployed Modal bridge: envelopes in, unwrap() out."""

    def __init__(self, logic):
        self.logic = logic
        self.release = None  # asyncio.Event to hold a call open

    async def _call(self, name, *args):
        if self.release is not None:
            await self.release.wait()
        return unwrap(getattr(self.logic, name)(*args))

    async def transcribe(self, audio, language):
        return await self._call("transcribe", audio, language)

    async def interpret(self, english, question):
        return await self._call("interpret", english, question)

    async def infer_answer(self, audio, session, question):
        return await self._call("infer_answer", audio, session, question)

    async def ready(self):
        return await self._call("ready")


class Harness:
    def __init__(self, *, token=TOKEN, env=None, **settings):
        self.whisper = Mock()
        self.whisper.transcribe.return_value = TextResult(
            PATIENT_TEXT + "，会起皮疹。", 0.56, {"language": "zh"}
        )
        self.translator = Mock()
        self.translator.to_english.return_value = TranslationResult(
            "I'm allergic to penicillin, so I get a rash.",
            0.98,
            {"bypassed": False, "http_status": 200},
            PATIENT_TEXT,
            "zh",
            "en",
        )
        self.translator.to_native.return_value = TranslationResult(
            "你报告了对青霉素过敏。是这样吗？",
            0.86,
            {"bypassed": False},
            "You reported an allergy to penicillin. Is that correct?",
            "en",
            "zh",
        )
        self.qwen = Mock()
        self.qwen.interpret.return_value = interpretation()
        service = ProvisionalInferenceService(self.whisper, self.translator, self.qwen)
        self.factory = Mock(side_effect=lambda: FakeRuntime(service))
        self.logic = GpuInferenceLogic(self.factory)
        self.gpu = FakeGpu(self.logic)
        self.preprocessor = Mock(ffmpeg="ffmpeg", ffprobe="ffprobe")
        self.preprocessor.normalize.return_value = AUDIO
        self.classifier = Mock()
        self.classifier.classify.return_value = ("zh: Chinese", 0.9999)
        self.classifier_factory = Mock(return_value=self.classifier)
        self.tts = Mock(voices={"zh": ("zh-CN-XiaoxiaoNeural", "zh-CN")})
        self.tts.synthesize.return_value = SpeechAudio(
            b"\xff\xf3fictional",
            "audio/mpeg",
            "zh-CN-XiaoxiaoNeural",
            "zh-CN",
            "zh",
            "questionnaire",
            0.66,
            False,
        )
        self.backends = CpuBackends(
            gpu=self.gpu,
            preprocessor=self.preprocessor,
            classifier_factory=self.classifier_factory,
            translator=self.translator,
            tts=self.tts,
            env=env
            if env is not None
            else {
                "TRANSLATOR_KEY": "x",
                "TRANSLATOR_REGION": "x",
                "TRANSLATOR_ENDPOINT": "x",
                "SPEECH_KEY": "x",
                "SPEECH_REGION": "x",
            },
        )
        self.app = create_app(
            self.backends, ServiceSettings(auth_token=token, **settings)
        )
        self.token = token

    async def acall(
        self, method, path, body=None, *, token=..., headers=None, raw=None
    ):
        token = self.token if token is ... else token
        data = (
            raw
            if raw is not None
            else (
                json.dumps(body, ensure_ascii=False).encode()
                if body is not None
                else b""
            )
        )
        hdrs = [(b"host", b"internal.test")]
        if token:
            hdrs.append((b"authorization", ("Bearer " + token).encode()))
        if body is not None:
            hdrs.append((b"content-type", b"application/json"))
        for key, value in (headers or {}).items():
            hdrs.append((key.lower().encode(), value.encode()))
        if not any(key == b"content-length" for key, _ in hdrs):
            hdrs.append((b"content-length", str(len(data)).encode()))
        hdrs = [(k, v) for k, v in hdrs if v != b"__omit__"]
        route, _, query = path.partition("?")
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": route,
            "raw_path": route.encode(),
            "query_string": query.encode(),
            "root_path": "",
            "headers": hdrs,
            "client": ("127.0.0.1", 1),
            "server": ("internal.test", 80),
        }
        chunks = [data] if not isinstance(raw, list) else raw
        queue = [
            {"type": "http.request", "body": chunk, "more_body": i < len(chunks) - 1}
            for i, chunk in enumerate(chunks)
        ]

        async def receive():
            if queue:
                return queue.pop(0)
            await asyncio.Event().wait()

        messages = []

        async def send(message):
            messages.append(message)

        await self.app(scope, receive, send)
        start = next(m for m in messages if m["type"] == "http.response.start")
        payload = b"".join(
            m.get("body", b"") for m in messages if m["type"] == "http.response.body"
        )
        headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
        return start["status"], headers, payload

    def call(self, *args, **kwargs):
        return asyncio.run(self.acall(*args, **kwargs))

    def json(self, *args, **kwargs):
        status, headers, payload = self.call(*args, **kwargs)
        return status, headers, json.loads(payload)


PROTECTED = [
    ("GET", "/v1/ready", None),
    ("POST", "/v1/audio/preprocess", {"audio_base64": AUDIO_B64}),
    ("POST", "/v1/audio/detect-language", {"audio_base64": AUDIO_B64}),
    ("POST", "/v1/transcribe", {"audio_base64": AUDIO_B64, "session": SESSION}),
    (
        "POST",
        "/v1/translate",
        {"text": PATIENT_TEXT, "source_language": "zh", "target_language": "en"},
    ),
    ("POST", "/v1/interpret", {"english_text": "No allergies.", "question": QUESTION}),
    (
        "POST",
        "/v1/answers/infer",
        {"audio_base64": AUDIO_B64, "session": SESSION, "question": QUESTION},
    ),
    ("POST", "/v1/tts", {"text": "您今天哪里不舒服？", "language": "zh"}),
]


class AuthenticationTests(unittest.TestCase):
    def test_health_is_public_and_minimal(self):
        h = Harness()
        status, _, body = h.json("GET", "/v1/health", token=None)
        self.assertEqual(status, 200)
        self.assertEqual(
            body, {"status": "ok", "service": "voice-ai-service", "api_version": "v1"}
        )

    def test_every_capability_rejects_missing_and_wrong_tokens(self):
        h = Harness()
        for method, path, body in PROTECTED:
            for token in (None, "wrong-token", ""):
                with self.subTest(path=path, token=token):
                    status, headers, data = h.json(method, path, body, token=token)
                    self.assertEqual(status, 401)
                    self.assertEqual(headers["www-authenticate"], "Bearer")
                    self.assertEqual(data["error"]["code"], "unauthorized")
                    self.assertFalse(data["error"]["retryable"])
        h.preprocessor.normalize.assert_not_called()
        h.translator.to_english.assert_not_called()
        h.tts.synthesize.assert_not_called()
        h.factory.assert_not_called()

    def test_non_bearer_scheme_rejected_and_case_insensitive_bearer_accepted(self):
        h = Harness()
        status, _, _ = h.json(
            "GET", "/v1/ready", token=None, headers={"Authorization": "Basic " + TOKEN}
        )
        self.assertEqual(status, 401)
        status, _, _ = h.json(
            "GET", "/v1/ready", token=None, headers={"Authorization": "bearer " + TOKEN}
        )
        self.assertEqual(status, 200)

    def test_fails_closed_when_token_not_configured(self):
        h = Harness(token=None)
        status, _, body = h.json("GET", "/v1/ready", token="anything")
        self.assertEqual(
            (status, body["error"]["code"]), (503, "service_auth_not_configured")
        )
        self.assertEqual(h.json("GET", "/v1/health", token=None)[0], 200)

    def test_auth_is_checked_before_body_is_read(self):
        h = Harness(max_body_bytes=100)
        status, _, body = h.json(
            "POST", "/v1/audio/preprocess", raw=b"x" * 500, token=None
        )
        self.assertEqual((status, body["error"]["code"]), (401, "unauthorized"))

    def test_unknown_path_hides_existence_without_auth(self):
        h = Harness()
        self.assertEqual(h.json("GET", "/v1/nope", token=None)[0], 401)
        status, _, body = h.json("GET", "/v1/nope")
        self.assertEqual((status, body["error"]["code"]), (404, "not_found"))


class BoundsAndValidationTests(unittest.TestCase):
    def test_declared_and_streamed_oversized_bodies_rejected(self):
        h = Harness(max_body_bytes=100)
        status, _, body = h.json("POST", "/v1/audio/preprocess", raw=b"x" * 101)
        self.assertEqual((status, body["error"]["code"]), (413, "request_too_large"))
        status, _, body = h.json(
            "POST",
            "/v1/audio/preprocess",
            raw=[b"x" * 60, b"x" * 60],
            headers={"content-length": "__omit__"},
        )
        self.assertEqual((status, body["error"]["code"]), (413, "request_too_large"))
        h.preprocessor.normalize.assert_not_called()

    def test_validation_errors_never_echo_patient_text(self):
        h = Harness()
        status, _, payload = h.call(
            "POST",
            "/v1/translate",
            {"text": PATIENT_TEXT, "source_language": "xx", "target_language": "en"},
        )
        body = json.loads(payload)
        self.assertEqual((status, body["error"]["code"]), (422, "invalid_request"))
        self.assertIn("body.source_language", body["error"]["fields"])
        self.assertNotIn(PATIENT_TEXT, payload.decode())

    def test_question_and_session_definitions_are_validated(self):
        h = Harness()
        bad_questions = [
            {**QUESTION, "fields": QUESTION["fields"] * 2},
            {**QUESTION, "fields": [{**QUESTION["fields"][0], "role": "diagnosis"}]},
            {**QUESTION, "fields": []},
            {**QUESTION, "text": "   "},
            {**QUESTION, "unexpected": True},
        ]
        for question in bad_questions:
            with self.subTest(question=question):
                status, _, _ = h.json(
                    "POST", "/v1/interpret", {"english_text": "x", "question": question}
                )
                self.assertEqual(status, 422)
        # Detection alone (revision 0) is not a confirmed language.
        status, _, body = h.json(
            "POST",
            "/v1/answers/infer",
            {
                "audio_base64": AUDIO_B64,
                "session": {**SESSION, "language_revision": 0},
                "question": QUESTION,
            },
        )
        self.assertEqual(status, 422)
        self.assertIn("body.session.language_revision", body["error"]["fields"])
        h.factory.assert_not_called()

    def test_invalid_base64_and_audio_errors_map_to_http_codes(self):
        h = Harness()
        status, _, body = h.json(
            "POST", "/v1/audio/preprocess", {"audio_base64": "not base64!!"}
        )
        self.assertEqual((status, body["error"]["code"]), (422, "invalid_audio_base64"))
        for error, expected in [
            (AudioError("audio_too_large", 413), 413),
            (AudioError("unsupported_audio_container", 415), 415),
            (AudioError("silent_or_too_quiet_audio"), 422),
            (AudioError("audio_decoder_unavailable", 503), 503),
        ]:
            h.preprocessor.normalize.side_effect = error
            status, _, body = h.json(
                "POST", "/v1/audio/preprocess", {"audio_base64": AUDIO_B64}
            )
            self.assertEqual((status, body["error"]["code"]), (expected, error.code))
            self.assertEqual(body["error"]["component"], "audio")

    def test_request_id_echoed_or_generated_and_no_store(self):
        h = Harness()
        _, headers, body = h.json(
            "GET", "/v1/ready", headers={"X-Request-ID": "r1-abc_1"}
        )
        self.assertEqual(
            (headers["x-request-id"], body["request_id"]), ("r1-abc_1", "r1-abc_1")
        )
        self.assertEqual(headers["cache-control"], "no-store")
        _, headers, _ = h.json("GET", "/v1/ready", headers={"X-Request-ID": "bad id\n"})
        self.assertRegex(headers["x-request-id"], r"^[0-9a-f]{32}$")

    def test_unexpected_exception_returns_opaque_500(self):
        h = Harness()
        h.preprocessor.normalize.side_effect = RuntimeError("secret provider detail")
        status, _, payload = h.call(
            "POST", "/v1/audio/preprocess", {"audio_base64": AUDIO_B64}
        )
        self.assertEqual(status, 500)
        self.assertEqual(json.loads(payload)["error"]["code"], "internal_error")
        self.assertNotIn(b"secret provider detail", payload)


class CpuCapabilityTests(unittest.TestCase):
    def test_preprocess_returns_normalized_metadata(self):
        h = Harness()
        status, _, body = h.json(
            "POST",
            "/v1/audio/preprocess",
            {"audio_base64": AUDIO_B64, "content_type": "audio/wav"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["audio"]["sample_rate"], 16000)
        h.preprocessor.normalize.assert_called_once_with(wav_bytes(), "audio/wav")

    def test_detection_requires_confirmation_and_never_starts_gpu(self):
        h = Harness()
        status, _, body = h.json(
            "POST", "/v1/audio/detect-language", {"audio_base64": AUDIO_B64}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["detection"]["language"], "zh")
        self.assertTrue(body["detection"]["needs_confirmation"])
        self.assertFalse(body["persisted"])
        h.json("POST", "/v1/audio/detect-language", {"audio_base64": AUDIO_B64})
        h.classifier_factory.assert_called_once()  # Loaded once per worker.
        h.factory.assert_not_called()

    def test_low_score_and_unsupported_label_request_manual_selection(self):
        h = Harness()
        for label, score, language in [
            ("zh: Chinese", 0.5, "zh"),
            ("jw: Javanese", 0.99, None),
        ]:
            h.classifier.classify.return_value = (label, score)
            _, _, body = h.json(
                "POST", "/v1/audio/detect-language", {"audio_base64": AUDIO_B64}
            )
            self.assertEqual(body["detection"]["language"], language)
            self.assertTrue(body["detection"]["needs_manual_selection"])

    def test_language_id_unavailable_is_503_and_reported(self):
        h = Harness()
        h.classifier_factory.side_effect = LanguageIdUnavailable(
            "verified_language_model_cache_required"
        )
        status, _, body = h.json(
            "POST", "/v1/audio/detect-language", {"audio_base64": AUDIO_B64}
        )
        self.assertEqual(
            (status, body["error"]["code"]),
            (503, "verified_language_model_cache_required"),
        )
        _, _, ready = h.json("GET", "/v1/ready")
        self.assertEqual(ready["components"]["language_id"]["state"], "unavailable")
        self.assertEqual(ready["status"], "degraded")

    def test_translate_dispatches_both_directions_and_requires_english_pivot(self):
        h = Harness()
        _, _, forward = h.json(
            "POST",
            "/v1/translate",
            {"text": PATIENT_TEXT, "source_language": "zh", "target_language": "en"},
        )
        self.assertEqual(forward["original_text"], PATIENT_TEXT)
        self.assertTrue(forward["provisional"])
        _, _, reverse = h.json(
            "POST",
            "/v1/translate",
            {
                "text": "Is that correct?",
                "source_language": "en",
                "target_language": "zh",
            },
        )
        self.assertEqual(reverse["target_language"], "zh")
        h.translator.to_native.assert_called_once_with("Is that correct?", "zh")
        status, _, body = h.json(
            "POST",
            "/v1/translate",
            {"text": "x", "source_language": "zh", "target_language": "ms"},
        )
        self.assertEqual(
            (status, body["error"]["code"]), (422, "english_pivot_required")
        )

    def test_translator_failures_map_to_retryable_statuses(self):
        h = Harness()
        for code, status, retryable in [
            ("translator_timeout", 504, True),
            ("translator_http_failure", 502, True),
            ("translator_configuration_error", 503, False),
        ]:
            h.translator.to_english.side_effect = InferenceFailure("translator", code)
            got, _, body = h.json(
                "POST",
                "/v1/translate",
                {"text": "x", "source_language": "zh", "target_language": "en"},
            )
            self.assertEqual((got, body["error"]["code"]), (status, code))
            self.assertEqual(body["error"]["retryable"], retryable)

    def test_tts_returns_mp3_with_metadata_headers(self):
        h = Harness()
        status, headers, audio = h.call(
            "POST",
            "/v1/tts",
            {
                "text": "您今天哪里不舒服？",
                "language": "zh",
                "prompt_id": "chief_complaint",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"], "audio/mpeg")
        self.assertEqual(headers["x-tts-voice"], "zh-CN-XiaoxiaoNeural")
        self.assertEqual(headers["x-tts-cached"], "false")
        self.assertEqual(audio, b"\xff\xf3fictional")
        h.tts.synthesize.assert_called_once_with(
            "您今天哪里不舒服？", "zh", "questionnaire", prompt_id="chief_complaint"
        )

    def test_tts_failure_keeps_displayed_text_fallback(self):
        h = Harness()
        for code, status in [("tts_timeout", 504), ("tts_synthesis_failed", 502)]:
            h.tts.synthesize.side_effect = InferenceFailure("tts", code)
            got, headers, payload = h.call(
                "POST", "/v1/tts", {"text": "您好", "language": "zh"}
            )
            body = json.loads(payload)
            self.assertEqual((got, body["error"]["code"]), (status, code))
            self.assertEqual(body["fallback"], "display_text")
            self.assertTrue(headers["content-type"].startswith("application/json"))

    def test_cpu_capabilities_never_start_gpu_worker(self):
        h = Harness()
        for method, path, body in PROTECTED:
            if path in {"/v1/transcribe", "/v1/interpret", "/v1/answers/infer"}:
                continue
            h.call(method, path, body)
        h.factory.assert_not_called()


class GpuCapabilityTests(unittest.TestCase):
    def test_transcribe_echoes_session_and_handles_unresolved(self):
        h = Harness()
        status, _, body = h.json(
            "POST", "/v1/transcribe", {"audio_base64": AUDIO_B64, "session": SESSION}
        )
        self.assertEqual((status, body["status"]), (200, "ok"))
        self.assertEqual(body["session"]["language_revision"], 1)
        h.whisper.transcribe.assert_called_once_with(AUDIO, "zh")
        h.whisper.transcribe.side_effect = InferenceFailure(
            "whisper", "empty_transcript", unresolved=True
        )
        status, _, body = h.json(
            "POST", "/v1/transcribe", {"audio_base64": AUDIO_B64, "session": SESSION}
        )
        self.assertEqual((status, body["status"]), (200, "unresolved"))
        self.assertIsNone(body["native_transcript"])
        self.assertFalse(body["errors"][0]["retryable"])

    def test_interpret_is_provisional_and_flags_review(self):
        h = Harness()
        _, _, body = h.json(
            "POST",
            "/v1/interpret",
            {"english_text": "Penicillin, rash.", "question": QUESTION},
        )
        self.assertEqual(body["status"], "provisional")
        self.assertEqual(
            (
                body["requires_confirmation"],
                body["patient_confirmed"],
                body["accepted_record"],
            ),
            (True, False, False),
        )
        self.assertEqual(body["question_revision"], 3)
        context = h.qwen.interpret.call_args.args[1]
        self.assertEqual([f.name for f in context.fields], ["allergen", "reaction"])
        h.qwen.interpret.return_value = interpretation(["allergen:evidence_required"])
        _, _, body = h.json(
            "POST", "/v1/interpret", {"english_text": "x", "question": QUESTION}
        )
        self.assertEqual(body["status"], "unresolved")
        self.assertEqual(body["errors"][0]["code"], "interpretation_requires_review")
        h.qwen.interpret.side_effect = InferenceFailure(
            "qwen", "malformed_model_output", unresolved=True
        )
        status, _, body = h.json(
            "POST", "/v1/interpret", {"english_text": "x", "question": QUESTION}
        )
        self.assertEqual(
            (status, body["status"], body["interpretation"]), (200, "unresolved", None)
        )

    def test_combined_inference_is_never_confirmed(self):
        h = Harness()
        status, _, body = h.json(
            "POST",
            "/v1/answers/infer",
            {"audio_base64": AUDIO_B64, "session": SESSION, "question": QUESTION},
        )
        self.assertEqual((status, body["status"]), (200, "provisional"))
        self.assertTrue(body["native_transcript"].startswith(PATIENT_TEXT))
        self.assertEqual(body["english_translation"][:13], "I'm allergic ")
        self.assertEqual(
            body["interpretation"]["fields"]["allergen"]["value"], "penicillin"
        )
        self.assertEqual(
            (
                body["requires_confirmation"],
                body["patient_confirmed"],
                body["accepted_record"],
            ),
            (True, False, False),
        )
        self.assertEqual(
            (body["session_id"], body["language_revision"], body["question_revision"]),
            ("fictional-session", 1, 3),
        )
        self.assertEqual(h.factory.call_count, 1)

    def test_stage_failure_preserves_earlier_stages_with_error_status(self):
        h = Harness()
        h.translator.to_english.side_effect = InferenceFailure(
            "translator", "translator_timeout"
        )
        status, _, body = h.json(
            "POST",
            "/v1/answers/infer",
            {"audio_base64": AUDIO_B64, "session": SESSION, "question": QUESTION},
        )
        self.assertEqual((status, body["status"]), (504, "error"))
        self.assertTrue(body["native_transcript"].startswith(PATIENT_TEXT))
        self.assertIsNone(body["english_translation"])
        self.assertEqual(
            body["errors"][0],
            {
                "component": "translator",
                "code": "translator_timeout",
                "retryable": True,
                "fields": [],
            },
        )
        self.assertFalse(body["patient_confirmed"])

    def test_audio_rejected_before_gpu_is_started(self):
        h = Harness()
        h.preprocessor.normalize.side_effect = AudioError("silent_or_too_quiet_audio")
        status, _, body = h.json(
            "POST",
            "/v1/answers/infer",
            {"audio_base64": AUDIO_B64, "session": SESSION, "question": QUESTION},
        )
        self.assertEqual(
            (status, body["error"]["code"]), (422, "silent_or_too_quiet_audio")
        )
        h.factory.assert_not_called()

    def test_concurrent_gpu_request_gets_429_not_queued(self):
        h = Harness()

        async def scenario():
            h.gpu.release = asyncio.Event()
            body = {"audio_base64": AUDIO_B64, "session": SESSION, "question": QUESTION}
            first = asyncio.create_task(h.acall("POST", "/v1/answers/infer", body))
            for _ in range(50):
                await asyncio.sleep(0.01)
                if (
                    h.app.middleware_stack is not None
                    and h.preprocessor.normalize.called
                ):
                    break
            await asyncio.sleep(0.05)
            second = await h.acall(
                "POST", "/v1/interpret", {"english_text": "x", "question": QUESTION}
            )
            h.gpu.release.set()
            return await first, second

        first, second = asyncio.run(scenario())
        self.assertEqual(first[0], 200)
        self.assertEqual(second[0], 429)
        body = json.loads(second[2])
        self.assertEqual(
            (body["error"]["code"], body["error"]["retryable"]), ("gpu_busy", True)
        )

    def test_deadline_returns_504(self):
        h = Harness(deadlines={**ServiceSettings().deadlines, "infer_answer": 0.05})

        async def scenario():
            h.gpu.release = asyncio.Event()  # Never released.
            return await h.acall(
                "POST",
                "/v1/answers/infer",
                {"audio_base64": AUDIO_B64, "session": SESSION, "question": QUESTION},
            )

        status, _, payload = asyncio.run(scenario())
        self.assertEqual(status, 504)
        self.assertEqual(
            json.loads(payload)["error"]["code"], "infer_answer_deadline_exceeded"
        )

    @patch("app.service.backends.shutil.which", return_value="/usr/bin/ffmpeg")
    def test_readiness_is_cheap_by_default_and_can_start_gpu(self, _which):
        h = Harness()
        _, _, body = h.json("GET", "/v1/ready")
        self.assertEqual(body["status"], "ready")
        self.assertEqual(body["components"]["gpu_inference"]["state"], "not_checked")
        self.assertEqual(body["components"]["language_id"]["state"], "not_loaded")
        self.assertEqual(body["supported_languages"], list(SUPPORTED_LANGUAGES))
        h.factory.assert_not_called()
        h.classifier_factory.assert_not_called()
        _, _, body = h.json("GET", "/v1/ready?gpu=true&language_id=true")
        self.assertEqual(body["components"]["gpu_inference"]["state"], "ready")
        self.assertEqual(body["components"]["language_id"]["state"], "loaded")
        self.assertNotIn("x", json.dumps(body["components"]["translator"]))

    def test_readiness_degraded_without_provider_configuration(self):
        h = Harness(env={})
        _, _, body = h.json("GET", "/v1/ready")
        self.assertEqual(body["status"], "degraded")
        self.assertEqual(body["components"]["tts"]["state"], "not_configured")


class GpuLogicTests(unittest.TestCase):
    def test_restarts_runtime_after_worker_level_timeout(self):
        h = Harness()
        h.logic.start()
        h.logic.runtime.alive = False  # e.g. Whisper worker killed on timeout
        envelope = h.logic.transcribe(AUDIO, "zh")
        self.assertTrue(envelope["ok"])
        self.assertEqual((h.logic.restarts, h.factory.call_count), (1, 2))

    def test_startup_failure_is_reported_and_retried(self):
        factory = Mock(
            side_effect=lambda: FakeRuntime(
                None, fail="verified_cached_models_required"
            )
        )
        logic = GpuInferenceLogic(factory)
        logic.start()
        envelope = logic.ready()
        self.assertEqual(envelope["error"]["code"], "verified_cached_models_required")
        self.assertEqual(factory.call_count, 2)
        with self.assertRaisesRegex(
            InferenceFailure, "verified_cached_models_required"
        ):
            unwrap(envelope)

    def test_envelopes_are_picklable_and_preserve_unresolved(self):
        h = Harness()
        h.whisper.transcribe.side_effect = InferenceFailure(
            "whisper", "empty_transcript", unresolved=True
        )
        envelope = pickle.loads(pickle.dumps(h.logic.transcribe(AUDIO, "zh")))
        with self.assertRaises(InferenceFailure) as caught:
            unwrap(envelope)
        self.assertTrue(caught.exception.unresolved)
        ok = pickle.loads(
            pickle.dumps(
                h.logic.infer_answer(
                    AUDIO,
                    schemas.SessionContext(**SESSION).to_state(),
                    schemas.QuestionDefinition(**QUESTION).to_context(),
                )
            )
        )
        self.assertFalse(ok["result"]["patient_confirmed"])

    def test_unexpected_exception_is_opaque(self):
        h = Harness()
        h.qwen.interpret.side_effect = KeyError("internal")
        envelope = h.logic.interpret(
            "x", schemas.QuestionDefinition(**QUESTION).to_context()
        )
        self.assertEqual(envelope["error"]["code"], "gpu_inference_failed")

    def test_cached_runtime_health_probe(self):
        runtime = CachedInferenceRuntime("/not-mounted")
        self.assertFalse(runtime.healthy())
        runtime.service = object()
        runtime.whisper_engine = Mock(process=Mock(is_alive=Mock(return_value=True)))
        runtime.qwen_process = Mock(poll=Mock(return_value=None))
        self.assertTrue(runtime.healthy())
        runtime.qwen_process.poll.return_value = -9  # killed after Qwen timeout
        self.assertFalse(runtime.healthy())
        runtime.qwen_process.poll.return_value = None
        runtime.whisper_engine.process = None  # Whisper closed after timeout
        self.assertFalse(runtime.healthy())


class ErrorPolicyTests(unittest.TestCase):
    def test_status_and_retry_mapping(self):
        for code, status in [
            ("whisper_busy", 429),
            ("qwen_timeout", 504),
            ("whisper_worker_unavailable", 503),
            ("tts_unsupported_language", 422),
            ("qwen_http_failure", 502),
            ("tts_authentication_failed", 502),
        ]:
            self.assertEqual(inference_status(code), status, code)
        self.assertFalse(is_retryable(502, "tts_authentication_failed"))
        self.assertTrue(is_retryable(503, "whisper_worker_unavailable"))
        self.assertFalse(is_retryable(422, "invalid_request"))

    def test_schema_language_codes_match_language_id(self):
        self.assertEqual(set(get_args(schemas.LanguageCode)), set(SUPPORTED_LANGUAGES))


class ContractArtifactTests(unittest.TestCase):
    """The committed OpenAPI and fixtures must match the implemented contract."""

    def test_committed_openapi_matches_implementation(self):
        app = create_app(None, ServiceSettings(auth_token="unused"))
        committed = (INTEGRATION / "openapi.json").read_text(encoding="utf-8")
        self.assertEqual(
            json.loads(committed),
            json.loads(openapi_json(app)),
            "Regenerate: uv run python -m app.service.export_openapi",
        )

    def test_openapi_declares_bearer_on_all_but_health(self):
        spec = json.loads((INTEGRATION / "openapi.json").read_text(encoding="utf-8"))
        self.assertEqual(
            spec["components"]["securitySchemes"]["bearerAuth"]["scheme"], "bearer"
        )
        expected = {
            "/v1/health",
            "/v1/ready",
            "/v1/audio/preprocess",
            "/v1/audio/detect-language",
            "/v1/transcribe",
            "/v1/translate",
            "/v1/interpret",
            "/v1/answers/infer",
            "/v1/tts",
        }
        self.assertEqual(set(spec["paths"]), expected)
        for path, item in spec["paths"].items():
            for operation in item.values():
                if path == "/v1/health":
                    self.assertEqual(operation["security"], [])
                else:
                    self.assertNotIn("security", operation)  # Inherits global bearer.

    def test_internal_fixtures_validate_against_schemas(self):
        models = {
            "POST /v1/audio/preprocess": (
                schemas.PreprocessRequest,
                schemas.PreprocessResponse,
            ),
            "POST /v1/audio/detect-language": (
                schemas.DetectLanguageRequest,
                schemas.DetectLanguageResponse,
            ),
            "POST /v1/transcribe": (
                schemas.TranscribeRequest,
                schemas.TranscribeResponse,
            ),
            "POST /v1/translate": (schemas.TranslateRequest, schemas.TranslateResponse),
            "POST /v1/interpret": (schemas.InterpretRequest, schemas.InterpretResponse),
            "POST /v1/answers/infer": (
                schemas.InferAnswerRequest,
                schemas.InferAnswerResponse,
            ),
            "POST /v1/tts": (schemas.TtsRequest, None),
            "GET /v1/ready": (None, schemas.ReadinessResponse),
            "GET /v1/health": (None, schemas.HealthResponse),
        }
        files = sorted((INTEGRATION / "fixtures" / "internal").glob("*.json"))
        self.assertGreaterEqual(len(files), 10)
        for path in files:
            with self.subTest(fixture=path.name):
                fixture = json.loads(path.read_text(encoding="utf-8"))
                request_model, response_model = models[fixture["endpoint"]]
                if fixture.get("request") is not None:
                    request_model.model_validate(fixture["request"])
                response = fixture["response"]
                if "error" in response:
                    schemas.ErrorResponse.model_validate(response)
                elif response_model is not None:
                    # Stage errors keep the full inference shape (non-2xx).
                    response_model.model_validate(response)
                self.assertTrue(fixture["fictional"])
                self.assertNotEqual(response.get("patient_confirmed"), True)

    def test_public_mock_fixtures_are_labelled_and_never_auto_confirm(self):
        files = sorted((INTEGRATION / "fixtures" / "public_mock").glob("*.json"))
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            with self.subTest(fixture=path.name):
                fixture = json.loads(path.read_text(encoding="utf-8"))
                self.assertIn("pending R1", fixture["contract_status"])
                response = fixture.get("response") or {}
                if response.get("status") == "pending_confirmation":
                    # A pending draft never advances and is never confirmed.
                    self.assertIsNone(response["next_question"])
                    self.assertEqual(
                        response["pending_answer"]["confirmation_state"],
                        "awaiting_confirmation",
                    )
