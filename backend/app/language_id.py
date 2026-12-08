"""Reusable CPU language suggestion and explicit session-language confirmation."""

import array
import math
import os
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from app.audio import SAMPLE_RATE, AudioError, AudioLimits, signal_level

SUPPORTED_LANGUAGES = ("en", "zh", "ms", "ta", "bn", "tl", "id")


class LanguageIdUnavailable(RuntimeError):
    """R1 maps to 503 without exposing model internals or recording content."""


class LanguageConflict(ValueError):
    """R1 maps stale/duplicate language changes to HTTP 409."""


class InvalidLanguage(ValueError):
    """R1 maps an invalid selection to HTTP 422."""


class Classifier(Protocol):
    def classify(self, pcm_s16le: bytes) -> tuple[str, float]: ...


class SpeechBrainCPUClassifier:
    """Once-per-worker factory reuses R2-02 local assets; never downloads weights."""

    def __init__(self, classifier):
        self.classifier = classifier
        self._lock = threading.Lock()

    @classmethod
    def from_cache(cls, model_root="/models", *, pins_path=None, work_dir=None):
        import json

        from model_runtime.artifacts import load_pins, verify_file

        pins_path = pins_path or Path(__file__).resolve().parents[1] / (
            "model_runtime/model-pins.json"
        )
        root = Path(model_root)
        pins = load_pins(pins_path)["models"]["speechbrain"]
        try:
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            if manifest["pins"]["models"]["speechbrain"] != pins:
                raise ValueError("Cached SpeechBrain revision differs from pins")
            directory = root / pins["directory"]
            for item in pins["files"]:
                verify_file(directory / item["name"], item)
        except (OSError, ValueError, KeyError) as exc:
            raise LanguageIdUnavailable(
                "verified_language_model_cache_required"
            ) from exc
        # Same local-path override / Linux symlink strategy as the successful R2-02.
        os.environ["HF_HUB_OFFLINE"] = "1"
        try:
            import torch
            from speechbrain.inference.classifiers import EncoderClassifier
            from speechbrain.utils.fetching import LocalStrategy

            torch.set_num_threads(4)
            classifier = EncoderClassifier.from_hparams(
                source=str(directory),
                savedir=str(
                    work_dir
                    or Path(tempfile.gettempdir()) / "voice-survey-voxlingua107"
                ),
                overrides={"pretrained_path": str(directory)},
                run_opts={"device": "cpu"},
                local_strategy=LocalStrategy.SYMLINK,
            )
            if {str(p.device) for p in classifier.parameters()} != {"cpu"}:
                raise ValueError("Language ID requires CPU parameters")
            classifier.hparams.label_encoder.expect_len(107)
            labels = classifier.hparams.label_encoder.lab2ind
            codes = {label.split(":", 1)[0] for label in labels}
            if not set(SUPPORTED_LANGUAGES) <= codes:
                raise ValueError("Missing target language labels")
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            raise LanguageIdUnavailable("cpu_language_classifier_unavailable") from exc
        return cls(classifier)

    def classify(self, pcm_s16le):
        label, score, _ = self.classify_ranked(pcm_s16le)
        return label, score

    def classify_ranked(self, pcm_s16le):
        import torch

        # Modal's pinned Linux/x86 runtime is little endian; input is PCM s16le.
        waveform = torch.frombuffer(bytearray(pcm_s16le), dtype=torch.int16)
        waveform = waveform.to(dtype=torch.float32).div_(32768).unsqueeze(0)
        try:
            with self._lock, torch.inference_mode():
                scores, log_score, _, labels = self.classifier.classify_batch(waveform)
                runner_up = scores.reshape(-1).topk(2).values[1].exp().item()
            return labels[0], float(log_score.exp().item()), float(runner_up)
        except (RuntimeError, ValueError, IndexError, TypeError) as exc:
            raise LanguageIdUnavailable("language_inference_failed") from exc


@dataclass(frozen=True)
class LanguageDetection:
    language: str | None
    score: float
    supported: bool
    needs_manual_selection: bool
    detected_label: str
    needs_confirmation: bool = True
    runner_up_score: float | None = None
    score_margin: float | None = None
    speech_seconds: float | None = None
    selection_ms: float | None = None
    classifier_ms: float | None = None
    model_load_ms: float | None = None
    preprocess_ms: float | None = None


def select_language_audio(pcm, limits):
    """Energy-based selection, not a speech/noise classifier. Preserve pauses.

    Choose the most active contiguous <=5 s window, then trim only its edges
    with 100 ms padding. Never concatenate phonemes or force an unsupported label.
    """
    signal_level(pcm, limits)
    samples = array.array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    size = SAMPLE_RATE // 50
    threshold = 32768**2 * 10 ** (limits.active_frame_dbfs / 10)
    active = [
        sum(x * x for x in samples[i : i + size]) / len(samples[i : i + size])
        >= threshold
        for i in range(0, len(samples), size)
    ]
    width = min(250, len(active))
    count = sum(active[:width])
    best, highest = 0, count
    for end in range(width, len(active)):
        count += active[end] - active[end - width]
        if count > highest:
            best, highest = end - width + 1, count
    indices = [i for i in range(best, best + width) if active[i]]
    if not indices:
        raise AudioError("silent_or_too_quiet_audio")
    start = max(best, indices[0] - 5) * size
    end = min(best + width, indices[-1] + 6) * size
    selected = pcm[2 * start : 2 * end]
    if len(selected) < SAMPLE_RATE * 2:
        raise AudioError("language_sample_too_short")
    return selected, sum(active[best : best + width]) / 50


class LanguageIdentifier:
    def __init__(
        self, classifier: Classifier, *, threshold=0.75, min_margin=0.15, limits=None
    ):
        if not 0 <= threshold <= 1 or not math.isfinite(threshold):
            raise ValueError("Invalid LID threshold")
        self.classifier = classifier
        self.threshold = threshold
        if not math.isfinite(min_margin) or not 0 <= min_margin <= 1:
            raise ValueError("Invalid LID margin")
        self.min_margin = min_margin
        self.limits = limits or AudioLimits()

    def detect(self, audio):
        if audio.sample_rate != SAMPLE_RATE or audio.channels != 1:
            raise AudioError("language_id_requires_16khz_mono")
        started = time.perf_counter()
        pcm, speech_seconds = select_language_audio(audio.pcm_s16le, self.limits)
        selection_ms = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        runner_up = None
        if callable(getattr(type(self.classifier), "classify_ranked", None)):
            label, score, runner_up = self.classifier.classify_ranked(pcm)
        else:
            label, score = self.classifier.classify(pcm)
        classifier_ms = (time.perf_counter() - started) * 1000
        if (
            not isinstance(label, str)
            or not label
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
        ):
            raise LanguageIdUnavailable("invalid_language_prediction")
        if not 0 <= score <= 1:
            raise LanguageIdUnavailable("invalid_language_prediction")
        if runner_up is not None and (
            not isinstance(runner_up, (int, float))
            or not math.isfinite(runner_up)
            or not 0 <= runner_up <= score
        ):
            raise LanguageIdUnavailable("invalid_language_prediction")
        margin = score - runner_up if runner_up is not None else None
        code = label.split(":", 1)[0].strip()
        supported = code in SUPPORTED_LANGUAGES
        return LanguageDetection(
            language=code if supported else None,
            score=score,
            supported=supported,
            needs_manual_selection=(
                not supported
                or score < self.threshold
                or (margin is not None and margin < self.min_margin)
            ),
            detected_label=label,
            runner_up_score=runner_up,
            score_margin=margin,
            speech_seconds=speech_seconds,
            selection_ms=selection_ms,
            classifier_ms=classifier_ms,
        )


@dataclass(frozen=True)
class SessionLanguageState:
    session_id: str
    language: str | None = None
    revision: int = 0
    source: Literal["detected", "manual"] | None = None


class SessionLanguageStore(Protocol):
    """R1 supplies an authorised, durable session adapter; no in-memory production DB.

    CAS must atomically persist language/source, increment revision, and raise
    LanguageConflict on mismatch. R1 owns question projection, consent and auth.
    """

    def get_language_state(self, session_id: str) -> SessionLanguageState: ...

    def compare_and_set_language(
        self,
        session_id: str,
        expected_revision: int,
        language: str,
        source: Literal["detected", "manual"],
    ) -> SessionLanguageState: ...


class SessionLanguageService:
    def __init__(self, preprocessor, identifier, sessions: SessionLanguageStore):
        self.preprocessor = preprocessor
        self.identifier = identifier
        self.sessions = sessions

    def detect_language(self, session_id, data, content_type=None):
        from dataclasses import asdict

        state = self.sessions.get_language_state(session_id)
        if state.language is not None:
            raise LanguageConflict("language_already_confirmed")
        audio = self.preprocessor.normalize(data, content_type)
        result = self.identifier.detect(audio)
        # Detection does not mutate session state or confirm anything.
        return {**asdict(result), "language_revision": state.revision}

    def confirm_language(
        self,
        session_id,
        language,
        *,
        expected_language_revision=None,
        source="detected",
    ):
        if (
            not isinstance(language, str)
            or language not in SUPPORTED_LANGUAGES
            or not isinstance(source, str)
            or source not in {"detected", "manual"}
        ):
            raise InvalidLanguage("unsupported_language_or_selection_source")
        state = self.sessions.get_language_state(session_id)
        if expected_language_revision is None:
            if state.language is not None or state.revision != 0:
                raise LanguageConflict("language_revision_required")
            expected_language_revision = 0
        if (
            type(expected_language_revision) is not int
            or expected_language_revision < 0
            or expected_language_revision != state.revision
        ):
            raise LanguageConflict("stale_language_revision")
        if state.language is not None and source != "manual":
            raise LanguageConflict("explicit_manual_language_change_required")
        return self.sessions.compare_and_set_language(
            session_id, expected_language_revision, language, source
        )
