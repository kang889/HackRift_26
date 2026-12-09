"""R1 side of R2's internal AI service (see R2_INTEGRATION.md).

Presents the service through the same ports the engine already uses, so sessions,
confirmation and persistence stay in R1 and nothing here can save an answer.
"""

import threading
import time
from dataclasses import dataclass
from types import SimpleNamespace

from app.audio import AudioError
from app.inference.types import InferenceFailure, InterpretationResult, PipelineResult
from app.language_id import LanguageDetection, LanguageIdUnavailable
from app.service.client import AiServiceError
from app.sessions import ApiError

MAX_AUDIO_BYTES = 3_000_000
BAD_AUDIO = {413, 415, 422}
# Well inside the GPU worker's scaledown window, so activity keeps it resident.
WARM_INTERVAL = 30.0


@dataclass(frozen=True)
class RemoteAudio:
    data: bytes
    content_type: str | None


class Preprocessor:
    """Decoding happens in R2's gateway; only the cheap bounds are checked here."""

    def normalize(self, data, content_type=None):
        if not data:
            raise AudioError("empty_audio")
        if len(data) > MAX_AUDIO_BYTES:
            raise AudioError("audio_too_large", 413)
        return RemoteAudio(data, content_type)


def _public(error: AiServiceError):
    if error.status in BAD_AUDIO:
        return AudioError(error.code, error.status)
    if error.status == 429:
        return ApiError(429, "inference_busy")
    return ApiError(503, "inference_unavailable")


def _rejects_confirmation(error: AiServiceError):
    """Input: service error | Action: check if only the optional confirmation
    spec was refused | Output: bool."""
    detail = (error.body or {}).get("error") or {}
    return error.status == 422 and "body.confirmation" in (detail.get("fields") or [])


class Identifier:
    def __init__(self, client):
        self.client = client

    def detect(self, audio):
        try:
            result = self.client.detect_language(audio.data, audio.content_type)
        except AiServiceError as exc:
            if exc.status in BAD_AUDIO:
                raise AudioError(exc.code, exc.status) from None
            raise LanguageIdUnavailable("language_detection_unavailable") from None
        return LanguageDetection(**result["detection"])


def _question(context, revision=None):
    return {
        "question_id": context.question_id,
        "question_revision": revision,
        "text": context.text,
        "fields": [
            {"name": f.name, "description": f.description, "role": f.role}
            for f in context.fields
        ],
    }


def _interpretation(raw):
    return InterpretationResult(
        raw["fields"],
        raw["uncertainty"],
        tuple(raw["issues"]),
        raw["seconds"],
        raw.get("metadata") or {},
    )


class Translator:
    def __init__(self, client):
        self.client = client

    def _translate(self, text, source, target):
        if source == target:
            return SimpleNamespace(text=text)
        try:
            result = self.client.translate(text, source, target)
        except AiServiceError as exc:
            raise InferenceFailure("translator", exc.code) from None
        return SimpleNamespace(text=result["text"])

    def to_english(self, text, language):
        return self._translate(text, language, "en")

    def to_native(self, text, language):
        return self._translate(text, "en", language)


class Interpreter:
    def __init__(self, client):
        self.client = client

    def interpret(self, english, context):
        try:
            result = self.client.interpret(english, _question(context))
        except AiServiceError as exc:
            raise InferenceFailure("qwen", exc.code) from None
        if not result.get("interpretation"):
            raise InferenceFailure("qwen", "interpretation_unresolved")
        return _interpretation(result["interpretation"])


class Inference:
    def __init__(self, client, *, clock=time.monotonic):
        self.client = client
        self.translator = Translator(client)
        self.qwen = Interpreter(client)
        self._clock = clock
        self._warm_lock = threading.Lock()
        self._warming = False
        # Last ping time per kind: GPU only, or GPU + language-ID model.
        self._last_warm = {False: None, True: None}

    # The service back-translates R1's confirmation inside the answer call.
    prepares_confirmation = True

    def warm(self, language_id=False):
        """Input: also preload language ID? | Action: start the GPU (and the LID
        model) early | Output: None. Failures surface on the real request."""
        try:
            self.client.readiness(gpu=True, language_id=language_id)
        except AiServiceError:
            pass  # The real request will report any problem.

    def warm_soon(self, language_id=False):
        """Input: also preload language ID? | Action: background ping, throttled |
        Output: bool started.

        Called on patient activity so the GPU's idle timer keeps resetting during
        an interview. At most one ping in flight and one per WARM_INTERVAL.
        """
        with self._warm_lock:
            now = self._clock()
            last = self._last_warm[language_id]
            recent = last is not None and now - last < WARM_INTERVAL
            if self._warming or recent:
                return False
            self._warming = True
            self._last_warm[False] = now  # Every ping warms the GPU.
            if language_id:
                self._last_warm[True] = now

        def ping():
            try:
                self.warm(language_id)
            finally:
                with self._warm_lock:
                    self._warming = False

        threading.Thread(target=ping, daemon=True).start()
        return True

    def process(self, audio, session, context, confirmation=None):
        """Input: audio, language state, question (+ confirmation spec) | Action:
        one remote inference call | Output: PipelineResult."""
        state = {
            "session_id": session.session_id,
            "language": session.language,
            "language_revision": session.revision,
            "language_source": session.source,
        }
        try:
            try:
                result = self.client.infer_answer(
                    audio.data,
                    audio.content_type,
                    state,
                    _question(context),
                    confirmation=confirmation,
                )
            except AiServiceError as exc:
                if confirmation is None or not _rejects_confirmation(exc):
                    raise
                # An older deployed service lacks this optional field. Stop
                # sending it; R1 then translates the confirmation itself.
                self.prepares_confirmation = False
                result = self.client.infer_answer(
                    audio.data, audio.content_type, state, _question(context)
                )
        except AiServiceError as exc:
            # A later stage failing keeps the transcript for manual correction.
            result = exc.body or {}
            if not result.get("native_transcript"):
                raise _public(exc) from None
        echoed = (result.get("session_id"), result.get("question_id"))
        if echoed != (session.session_id, context.question_id):
            raise ApiError(503, "inference_mismatch")
        raw = result.get("interpretation")
        return PipelineResult(
            result["status"],
            session.session_id,
            session.revision,
            context.question_id,
            session.language,
            result.get("native_transcript"),
            result.get("english_translation"),
            _interpretation(raw) if raw else None,
            latencies=result.get("latencies") or {},
            errors=tuple(result.get("errors") or ()),
            confirmation=result.get("confirmation"),
        )


class Speech:
    def __init__(self, client):
        self.client = client

    def synthesize(self, text, language, kind, *, prompt_id=None):
        try:
            audio, _ = self.client.synthesize(text, language, kind, prompt_id)
        except AiServiceError as exc:
            raise InferenceFailure("tts", exc.code) from None
        return SimpleNamespace(audio=audio, content_type="audio/mpeg")


def services(client):
    inference = Inference(client)
    return {
        "inference": inference,
        "helper_translator": inference.translator,
        "preprocessor": Preprocessor(),
        "identifier": Identifier(client),
        "tts": Speech(client),
    }
