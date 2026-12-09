"""Capability backends for the internal AI service; injectable and mockable.

CPU capabilities (audio, language ID, translation, TTS) run in the gateway and
never start the GPU worker. GPU capabilities (Whisper, Qwen, combined answer
inference) are delegated to an injected `gpu` object, so R1 and tests can
substitute a mock without Modal, models or credentials.
"""

import asyncio
import os
import shutil
import threading
import time
from dataclasses import asdict, is_dataclass, replace

from app.audio import AudioPreprocessor
from app.inference.types import InferenceFailure
from app.language_id import LanguageIdentifier, LanguageIdUnavailable
from app.language_policy import LanguagePolicy

TRANSLATOR_KEYS = ("TRANSLATOR_KEY", "TRANSLATOR_REGION", "TRANSLATOR_ENDPOINT")
SPEECH_KEYS = ("SPEECH_KEY", "SPEECH_REGION")


def as_dict(value):
    """Input: dataclass or dict | Action: convert | Output: plain dict."""
    return asdict(value) if is_dataclass(value) else value


def unwrap(envelope):
    """Input: GPU envelope | Action: re-raise failures | Output: result dict.

    Envelopes cross the Modal boundary instead of exceptions because
    InferenceFailure's keyword-only fields do not survive pickling.
    """
    if envelope.get("ok"):
        return envelope["result"]
    error = envelope.get("error") or {}
    raise InferenceFailure(
        error.get("component", "runtime"),
        error.get("code", "gpu_inference_failed"),
        unresolved=bool(error.get("unresolved")),
    )


class CpuBackends:
    """Gateway-side capabilities; models/clients created once per worker, lazily."""

    def __init__(
        self,
        *,
        gpu,
        preprocessor=None,
        classifier_factory=None,
        translator=None,
        tts=None,
        lid_threshold=0.75,
        env=None,
    ):
        self.gpu = gpu
        self.preprocessor = preprocessor or AudioPreprocessor()
        self._classifier_factory = classifier_factory
        self._identifier = None
        self._lid_error = None
        self._lid_lock = threading.Lock()
        self.lid_threshold = lid_threshold
        if translator is None:
            from app.inference.translator import AzureTranslatorAdapter

            translator = AzureTranslatorAdapter()
        if tts is None:
            from app.inference.tts import AzureTtsAdapter

            tts = AzureTtsAdapter()
        self.translator, self.tts = translator, tts
        self.env = os.environ if env is None else env

    # ----- CPU capabilities (sync; the API runs them in a threadpool) -----

    def preprocess(self, data, content_type):
        """Input: upload bytes/MIME | Action: bounded FFmpeg | Output: audio."""
        return self.preprocessor.normalize(data, content_type)

    def _get_identifier(self):
        # Input: none | Action: load SpeechBrain once | Output: LanguageIdentifier.
        with self._lid_lock:
            if self._identifier is None:
                if self._classifier_factory is None:
                    raise LanguageIdUnavailable("language_id_not_configured")
                try:
                    classifier = self._classifier_factory()
                except LanguageIdUnavailable as exc:
                    self._lid_error = str(exc)
                    raise
                try:
                    path = self.env.get("LID_POLICY_PATH")
                    policy = LanguagePolicy.from_file(path) if path else None
                    self._identifier = LanguageIdentifier(
                        classifier, threshold=self.lid_threshold, policy=policy
                    )
                except (OSError, ValueError, TypeError) as exc:
                    self._lid_error = "invalid_language_policy"
                    raise LanguageIdUnavailable(self._lid_error) from exc
                self._lid_error = None
            return self._identifier

    def detect_language(self, audio):
        """Input: NormalizedAudio | Action: CPU LID | Output: LanguageDetection."""
        started = time.perf_counter()
        identifier = self._get_identifier()
        load_ms = (time.perf_counter() - started) * 1000
        return replace(identifier.detect(audio), model_load_ms=load_ms)

    def translate(self, text, source, target):
        """Input: text/source/target | Action: Azure via English pivot | Output: result.

        Only native<->English is supported, matching the tested adapter.
        """
        if "en" not in (source, target):
            raise InferenceFailure("translator", "english_pivot_required")
        if target == "en":
            return self.translator.to_english(text, source)
        return self.translator.to_native(text, target)

    def synthesize(self, text, language, kind, prompt_id):
        """Input: approved native text | Action: Azure TTS | Output: SpeechAudio."""
        return self.tts.synthesize(text, language, kind, prompt_id=prompt_id)

    # ----- GPU capabilities (async; delegated, never started by CPU paths) -----

    async def transcribe(self, audio, language):
        return await self.gpu.transcribe(audio, language)

    async def interpret(self, english, question):
        return await self.gpu.interpret(english, question)

    async def infer_answer(self, audio, session, question):
        return await self.gpu.infer_answer(audio, session, question)

    # ----- readiness -----

    async def readiness(self, *, include_gpu=False, load_language_id=False):
        """Input: flags | Action: probe components | Output: component states.

        Default is cheap: it neither loads SpeechBrain nor starts the GPU.
        """
        decoder = shutil.which(self.preprocessor.ffmpeg) and shutil.which(
            self.preprocessor.ffprobe
        )
        components = {"audio_decoder": {"state": "ready" if decoder else "unavailable"}}
        if load_language_id:
            try:
                await asyncio.to_thread(self._get_identifier)
            except LanguageIdUnavailable:
                pass
        if self._identifier is not None:
            components["language_id"] = {"state": "loaded"}
        elif self._lid_error:
            components["language_id"] = {
                "state": "unavailable",
                "detail": self._lid_error,
            }
        else:
            components["language_id"] = {
                "state": "not_loaded",
                "detail": "Loads on first use; pass language_id=true to preload.",
            }
        components["translator"] = self._configured(TRANSLATOR_KEYS)
        tts = self._configured(SPEECH_KEYS)
        voices = getattr(self.tts, "voices", None)
        if voices:
            tts["metadata"] = {
                "voices": {code: voice for code, (voice, _) in voices.items()}
            }
        components["tts"] = tts
        if include_gpu:
            try:
                components["gpu_inference"] = {
                    "state": "ready",
                    "metadata": await self.gpu.ready(),
                }
            except InferenceFailure as exc:
                components["gpu_inference"] = {
                    "state": "unavailable",
                    "detail": exc.code,
                }
        else:
            components["gpu_inference"] = {
                "state": "not_checked",
                "detail": "Scales to zero; pass gpu=true to start or verify it.",
            }
        return components

    def _configured(self, keys):
        # Input: env keys | Action: presence only | Output: state (never values).
        present = all(str(self.env.get(key, "")).strip() for key in keys)
        return {"state": "configured" if present else "not_configured"}


class GpuInferenceLogic:
    """GPU-container logic: one resident Whisper+Qwen runtime, self-healing.

    Input: a factory returning an unstarted CachedInferenceRuntime-like object.
    Action: start once per container; restart after a worker-level timeout
            killed a model process; never persists or confirms anything.
    Output: picklable envelopes {"ok": bool, "result"|"error": ...}.
    """

    def __init__(self, runtime_factory):
        self.runtime_factory = runtime_factory
        self.runtime = None
        self.startup_error = None
        self.restarts = 0

    def start(self):
        # Input: none | Action: start runtime, record failure | Output: None.
        # A failure is recorded rather than raised so that Modal does not
        # crash-loop the container; each request retries startup once.
        try:
            runtime = self.runtime_factory()
            runtime.start()
            self.runtime, self.startup_error = runtime, None
        except InferenceFailure as exc:
            self.runtime, self.startup_error = None, exc.code
        except Exception:
            self.runtime, self.startup_error = None, "gpu_runtime_startup_failed"

    def close(self):
        # Input: none | Action: terminate model processes | Output: None.
        runtime, self.runtime = self.runtime, None
        if runtime is not None:
            try:
                runtime.close()
            except Exception:
                pass

    def _ensure(self):
        if self.runtime is not None and self.runtime.healthy():
            return self.runtime
        if self.runtime is not None:
            self.restarts += 1
        self.close()
        self.start()
        if self.runtime is None:
            raise InferenceFailure(
                "runtime", self.startup_error or "gpu_runtime_unavailable"
            )
        return self.runtime

    def _envelope(self, operation):
        try:
            return {"ok": True, "result": as_dict(operation(self._ensure()))}
        except InferenceFailure as exc:
            return {
                "ok": False,
                "error": {
                    "component": exc.component,
                    "code": exc.code,
                    "unresolved": exc.unresolved,
                },
            }
        except Exception:
            return {
                "ok": False,
                "error": {
                    "component": "runtime",
                    "code": "gpu_inference_failed",
                    "unresolved": False,
                },
            }

    def transcribe(self, audio, language):
        return self._envelope(lambda rt: rt.service.whisper.transcribe(audio, language))

    def interpret(self, english, question):
        return self._envelope(lambda rt: rt.service.qwen.interpret(english, question))

    def infer_answer(self, audio, session, question):
        return self._envelope(lambda rt: rt.service.process(audio, session, question))

    def ready(self):
        return self._envelope(
            lambda rt: {
                "state": "ready",
                "startup": dict(rt.startup_metadata),
                "restarts": self.restarts,
            }
        )
