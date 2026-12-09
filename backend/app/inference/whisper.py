"""Persistent, killable Whisper worker: cached Large V3, CUDA FP16, native ASR."""

import io
import multiprocessing
import threading
import time

from app.audio import SAMPLE_RATE, AudioError, AudioLimits, signal_level
from app.inference.types import InferenceFailure, TextResult
from app.language_id import SUPPORTED_LANGUAGES


def _warm_up(model):
    """Input: loaded model | Action: decode 1 s of silence once | Output: None.

    The first GPU decode pays one-off CUDA setup (~1 s measured). Doing it at
    container start keeps that off the patient's first answer. Best effort.
    """
    try:
        import numpy as np

        segments, _ = model.transcribe(
            np.zeros(SAMPLE_RATE, dtype=np.float32),
            language="en",
            task="transcribe",
            beam_size=5,
            vad_filter=False,
        )
        list(segments)
    except Exception:
        pass  # A failed warm-up must never block the real worker.


def whisper_worker(connection, model_path):
    """Spawn target; heavy imports stay outside local web/unit-test environment."""
    try:
        from faster_whisper import WhisperModel

        model = WhisperModel(
            model_path,
            device="cuda",
            compute_type="float16",
            cpu_threads=4,
            num_workers=1,
            local_files_only=True,
        )
        _warm_up(model)
        connection.send({"ready": True})
        while True:
            request = connection.recv()
            if request is None:
                break
            try:
                segments, info = model.transcribe(
                    io.BytesIO(request["wav"]),
                    language=request["language"],
                    task="transcribe",
                    beam_size=5,
                    vad_filter=False,
                )
                segments = list(segments)  # Generation is lazy; consume in worker.
                connection.send(
                    {
                        "text": " ".join(s.text.strip() for s in segments).strip(),
                        "language": info.language,
                        "duration": info.duration,
                        "language_probability": info.language_probability,
                        "segments": [
                            {
                                key: getattr(s, key)
                                for key in (
                                    "start",
                                    "end",
                                    "text",
                                    "avg_logprob",
                                    "no_speech_prob",
                                )
                            }
                            for s in segments
                        ],
                    }
                )
            except Exception:
                connection.send({"error": "whisper_inference_failed"})
    except Exception:
        # No traceback/text/provider body is returned through the service interface.
        try:
            connection.send({"error": "whisper_worker_unavailable"})
        except (OSError, EOFError):
            pass
    finally:
        connection.close()


class WhisperProcess:
    def __init__(self, model_path, *, startup_timeout=120):
        self.model_path = str(model_path)
        self.startup_timeout = startup_timeout
        self.process = None
        self.connection = None
        self._lock = threading.Lock()

    def start(self):
        if self.process is not None:
            raise InferenceFailure("whisper", "whisper_worker_already_started")
        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe()
        self.connection = parent
        self.process = context.Process(
            target=whisper_worker, args=(child, self.model_path), daemon=True
        )
        try:
            self.process.start()
            child.close()
            if not parent.poll(self.startup_timeout) or not parent.recv().get("ready"):
                raise InferenceFailure("whisper", "whisper_startup_failed")
        except (OSError, EOFError, InferenceFailure):
            self.close()
            raise InferenceFailure("whisper", "whisper_startup_failed") from None

    def transcribe(self, wav_bytes, language, timeout):
        if not self._lock.acquire(blocking=False):
            raise InferenceFailure("whisper", "whisper_busy")
        try:
            if self.process is None or not self.process.is_alive():
                raise InferenceFailure("whisper", "whisper_worker_unavailable")
            self.connection.send({"wav": wav_bytes, "language": language})
            if not self.connection.poll(timeout):
                # No abandoned background thread continues to use GPU after timeout.
                self.close()
                raise InferenceFailure("whisper", "whisper_timeout")
            result = self.connection.recv()
            if result.get("error"):
                raise InferenceFailure("whisper", "whisper_inference_failed")
            return result
        except (OSError, EOFError):
            self.close()
            raise InferenceFailure("whisper", "whisper_worker_failed") from None
        finally:
            self._lock.release()

    def close(self):
        if self.process is not None:
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(timeout=3)
                if self.process.is_alive():
                    self.process.kill()
                    self.process.join(timeout=3)
            self.process = None
        if self.connection is not None:
            self.connection.close()
            self.connection = None


class WhisperAdapter:
    def __init__(self, engine, *, timeout=30, revision=None):
        if timeout <= 0:
            raise ValueError("Positive Whisper timeout required")
        self.engine, self.timeout, self.revision = engine, timeout, revision

    def transcribe(self, audio, confirmed_language):
        started = time.perf_counter()
        if confirmed_language not in SUPPORTED_LANGUAGES:
            raise InferenceFailure("whisper", "confirmed_language_required")
        if not audio.pcm_s16le or not audio.wav_bytes:
            raise InferenceFailure("whisper", "empty_audio", unresolved=True)
        if audio.sample_rate != SAMPLE_RATE or audio.channels != 1:
            raise InferenceFailure("whisper", "preprocessed_audio_required")
        try:
            signal_level(audio.pcm_s16le, AudioLimits())
            result = self.engine.transcribe(
                audio.wav_bytes, confirmed_language, self.timeout
            )
        except AudioError as exc:
            raise InferenceFailure("whisper", exc.code, unresolved=True) from None
        except (TimeoutError, OSError, RuntimeError, ValueError) as exc:
            if isinstance(exc, InferenceFailure):
                raise
            code = (
                "whisper_timeout" if isinstance(exc, TimeoutError) else "whisper_failed"
            )
            raise InferenceFailure("whisper", code) from None
        text = result.get("text")
        if not isinstance(text, str) or not text.strip():
            raise InferenceFailure("whisper", "empty_transcript", unresolved=True)
        if len(text) > 4000:
            raise InferenceFailure("whisper", "transcript_too_long", unresolved=True)
        return TextResult(
            text.strip(),
            time.perf_counter() - started,
            {
                **{k: v for k, v in result.items() if k != "text"},
                "model": "whisper-large-v3",
                "revision": self.revision,
                "compute_type": "float16",
                "task": "transcribe",
            },
        )
