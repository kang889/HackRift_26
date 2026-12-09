"""Deterministic signal/decision tests, not a real-speaker accuracy benchmark."""

import array
import io
import json
import math
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock

from app.audio import AudioError, AudioLimits, NormalizedAudio
from app.language_calibration import recommend
from app.language_id import SUPPORTED_LANGUAGES, LanguageIdentifier
from app.language_policy import LanguagePolicy
from app.language_signal import prepare_language_audio
from app.service.backends import CpuBackends


def tone(seconds, amplitude=6000, frequency=220):
    return array.array(
        "h",
        (
            round(amplitude * math.sin(math.tau * frequency * i / 16000))
            for i in range(round(seconds * 16000))
        ),
    ).tobytes()


def normalized(pcm):
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return NormalizedAudio(out.getvalue(), pcm, len(pcm) / 32000, -20)


class LanguageSignalTests(unittest.TestCase):
    def test_dc_offset_and_isolated_clicks_do_not_become_language_samples(self):
        cases = [array.array("h", [4000] * 32000).tobytes()]
        samples = array.array("h", [0] * 32000)
        for start in range(0, len(samples), 3200):
            samples[start : start + 320] = array.array("h", [12000] * 320)
        cases.append(samples.tobytes())
        for pcm in cases:
            with self.subTest(case=len(cases)), self.assertRaises(AudioError):
                prepare_language_audio(pcm, AudioLimits())

    def test_noisy_background_does_not_prevent_clear_speech_selection(self):
        # Steady tone is only a deterministic noise surrogate, not a room test.
        background = tone(8, 1000, 800)
        samples = array.array("h", background)
        voice = array.array("h", tone(1.4, 8000))
        start = 6 * 16000
        for i, value in enumerate(voice):
            samples[start + i] += value
        result = prepare_language_audio(samples.tobytes(), AudioLimits())
        self.assertGreater(result.active_seconds, 1.2)
        self.assertLess(len(result.pcm), 2 * 32000)

    def test_internal_pauses_preserved_and_subsecond_phrase_allowed(self):
        data = tone(0.4) + bytes(3200) + tone(0.4)
        result = prepare_language_audio(data, AudioLimits())
        self.assertEqual(len(result.pcm), len(data))
        self.assertAlmostEqual(result.active_seconds, 0.8, delta=0.04)
        self.assertGreaterEqual(len(result.pcm), 0.8 * 32000)

    def test_low_rumble_is_attenuated_without_amplifying_speech(self):
        def power(pcm):
            return sum(v * v for v in array.array("h", pcm)) / (len(pcm) / 2)

        raw = tone(2, frequency=30)
        filtered = prepare_language_audio(raw, AudioLimits()).pcm
        self.assertLess(power(filtered), power(raw) * 0.25)
        speech = tone(2, frequency=220)
        self.assertLess(
            power(prepare_language_audio(speech, AudioLimits()).pcm), power(speech)
        )

    def test_short_scores_are_held_and_heavily_clipped_audio_is_not_trusted(self):
        classifier = Mock(classify=Mock(return_value=("zh: Chinese", 0.8)))
        lid = LanguageIdentifier(classifier)
        self.assertTrue(lid.detect(normalized(tone(0.9))).needs_manual_selection)
        self.assertFalse(lid.detect(normalized(tone(2))).needs_manual_selection)
        classifier.classify.return_value = ("zh: Chinese", 0.99)
        clipped = array.array(
            "h", [32767 if i % 80 < 40 else -32768 for i in range(32000)]
        ).tobytes()
        result = lid.detect(normalized(clipped))
        self.assertEqual(result.language, "zh")
        self.assertTrue(result.needs_manual_selection)
        self.assertTrue(result.needs_confirmation)


class LanguagePolicyTests(unittest.TestCase):
    def test_invalid_policy_cannot_silently_weaken_short_speech_checks(self):
        for overrides in (
            {"threshold": float("nan")},
            {"threshold": True},
            {"short_seconds": 0},
            {"threshold": 0.9, "short_threshold": 0.8},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                LanguagePolicy(**overrides)

    def test_policy_file_is_loaded_by_the_cpu_gateway(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "policy.json"
            policy = LanguagePolicy(threshold=0.8)
            path.write_text(json.dumps(policy.document()), encoding="utf-8")
            backends = CpuBackends(
                gpu=Mock(),
                classifier_factory=lambda: Mock(),
                translator=Mock(),
                tts=Mock(),
                env={"LID_POLICY_PATH": str(path)},
            )
            self.assertEqual(backends._get_identifier().policy, policy)
            path.write_text('{"version": 99}', encoding="utf-8")
            broken = CpuBackends(
                gpu=Mock(),
                classifier_factory=lambda: Mock(),
                translator=Mock(),
                tts=Mock(),
                env={"LID_POLICY_PATH": str(path)},
            )
            with self.assertRaisesRegex(RuntimeError, "invalid_language_policy"):
                broken._get_identifier()

    def records(self):
        return [
            {
                "split": split,
                "detector_version": "r2v2",
                "model_revision": "fictional-unit-test-revision",
                "speaker_id": split + code,
                "reviewed": True,
                "expected_language": code,
                "predicted_language": code,
                "score": 0.8,
                "runner_up_score": 0.05,
                "speech_seconds": 2.0,
            }
            for split in ("development", "evaluation")
            for code in SUPPORTED_LANGUAGES
        ]

    def test_calibration_reports_coverage_and_held_out_failures(self):
        records = self.records()
        report = recommend(records, min_per_language=1)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["evaluation"]["coverage"], 1)
        records[-1]["predicted_language"] = "ms"
        failed = recommend(records, min_per_language=1)
        self.assertEqual(
            failed["candidate"],
            report["candidate"],
            "evaluation must never tune the candidate",
        )
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(failed["evaluation"]["wrong_suggestions"], 1)

    def test_unreviewed_leaking_or_insufficient_feedback_is_rejected(self):
        for modify in (
            lambda rows: rows[0].update(reviewed=False),
            lambda rows: rows[-1].update(speaker_id=rows[0]["speaker_id"]),
            lambda rows: rows.pop(),
            lambda rows: rows[0].update(score=float("nan")),
        ):
            records = self.records()
            modify(records)
            with self.assertRaises(ValueError):
                recommend(records, min_per_language=1)
        with self.assertRaises(ValueError):
            recommend(self.records())
