"""Standalone R2-04 tests; decoder, model and teammate session port are injectable."""

import io
import json
import math
import struct
import subprocess
import tempfile
import unittest
import wave
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from app.audio import AudioError, AudioPreprocessor, NormalizedAudio
from app.language_id import (
    SUPPORTED_LANGUAGES,
    InvalidLanguage,
    LanguageConflict,
    LanguageIdentifier,
    LanguageIdUnavailable,
    SessionLanguageService,
    SessionLanguageState,
    SpeechBrainCPUClassifier,
)


def pcm(seconds=1, silent=False):
    return b"".join(
        struct.pack(
            "<h", 0 if silent else int(8000 * math.sin(i * math.tau * 220 / 16000))
        )
        for i in range(round(seconds * 16000))
    )


def wav_bytes(data):
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(data)
    return output.getvalue()


def audio(seconds=1, silent=False):
    data = pcm(seconds, silent)
    return NormalizedAudio(wav_bytes(data), data, seconds, -15.0)


class MockSessions:
    """Test-only persistence substitute for R1/R5's unavailable durable adapter."""

    def __init__(self):
        self.state = SessionLanguageState("fictional-session")
        self.writes = 0

    def get_language_state(self, session_id):
        if session_id != self.state.session_id:
            raise KeyError("Unknown authorised test session")
        return self.state

    def compare_and_set_language(self, session_id, expected_revision, language, source):
        if self.get_language_state(session_id).revision != expected_revision:
            raise LanguageConflict("stale_language_revision")
        self.writes += 1
        self.state = SessionLanguageState(
            session_id, language, expected_revision + 1, source
        )
        return self.state


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.processor = AudioPreprocessor(temp_root=self.tmp.name)

    def decoder(self, normalized=None, probe=None):
        normalized = normalized if normalized is not None else wav_bytes(pcm())
        probe = probe or {
            "streams": [{"codec_type": "audio", "codec_name": "pcm_s16le"}]
        }

        def run(command, **kwargs):
            if command[0] == "ffprobe":
                return subprocess.CompletedProcess(
                    command, 0, json.dumps(probe).encode()
                )
            Path(command[-1]).write_bytes(normalized)
            return subprocess.CompletedProcess(command, 0, b"")

        return patch("app.audio.subprocess.run", side_effect=run)

    def assert_code(self, code, operation):
        with self.assertRaises(AudioError) as caught:
            operation()
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

    def test_valid_conversion_returns_pcm_and_cleans_temporary_files(self):
        with self.decoder():
            result = self.processor.normalize(wav_bytes(pcm()), "audio/wav; codecs=pcm")
        self.assertEqual(result.pcm_s16le, pcm())
        self.assertEqual(
            (result.sample_rate, result.channels, result.duration_seconds),
            (16000, 1, 1),
        )
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

    def test_empty_oversized_and_disguised_playlist_never_reach_decoder(self):
        with patch("app.audio.subprocess.run") as run:
            self.assert_code("empty_audio", lambda: self.processor.normalize(b""))
            self.assert_code(
                "audio_too_large", lambda: self.processor.normalize(b"x" * 3_000_001)
            )
            self.assert_code(
                "unsupported_audio_container",
                lambda: self.processor.normalize(b"#EXTM3U\nhttps://invalid.test"),
            )
            run.assert_not_called()

    def test_mime_cannot_override_actual_container(self):
        self.assert_code(
            "unsupported_or_mismatched_audio_mime",
            lambda: self.processor.normalize(wav_bytes(pcm()), "audio/mp4"),
        )

    def test_corrupt_audio_and_decoder_timeout_clean_up(self):
        with patch(
            "app.audio.subprocess.run",
            return_value=subprocess.CompletedProcess(
                [], 1, b"", b"private decoder details"
            ),
        ):
            self.assert_code(
                "invalid_or_corrupt_audio",
                lambda: self.processor.normalize(b"RIFFxxxxWAVEbad"),
            )
        with patch(
            "app.audio.subprocess.run",
            side_effect=subprocess.TimeoutExpired("ffprobe", 5),
        ):
            self.assert_code(
                "audio_decode_timeout",
                lambda: self.processor.normalize(wav_bytes(pcm())),
            )

    def test_missing_decoder_is_actionable_unavailable_error(self):
        with patch("app.audio.subprocess.run", side_effect=FileNotFoundError()):
            with self.assertRaises(AudioError) as caught:
                self.processor.normalize(wav_bytes(pcm()))
        self.assertEqual(caught.exception.http_status, 503)
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

    def test_silence_and_short_sound_are_rejected(self):
        with self.decoder(wav_bytes(pcm(silent=True))):
            self.assert_code(
                "silent_or_too_quiet_audio",
                lambda: self.processor.normalize(wav_bytes(pcm())),
            )
        with self.decoder(wav_bytes(pcm(0.1))):
            self.assert_code(
                "audio_too_short", lambda: self.processor.normalize(wav_bytes(pcm()))
            )

    def test_overlong_metadata_and_lying_metadata_are_both_rejected(self):
        probe = {
            "streams": [{"codec_type": "audio", "codec_name": "pcm_s16le"}],
            "format": {"duration": "21"},
        }
        with self.decoder(probe=probe):
            self.assert_code(
                "audio_too_long", lambda: self.processor.normalize(wav_bytes(pcm()))
            )
        # Container claims only one second, but bounded decoded output exceeds 20.
        probe["format"]["duration"] = "1"
        with self.decoder(wav_bytes(pcm(20.1)), probe):
            self.assert_code(
                "audio_too_long", lambda: self.processor.normalize(wav_bytes(pcm()))
            )

    def test_video_and_unsupported_codec_are_rejected(self):
        for streams, code in [
            (
                [{"codec_type": "video", "codec_name": "h264"}],
                "audio_only_single_stream_required",
            ),
            ([{"codec_type": "audio", "codec_name": "mp3"}], "unsupported_audio_codec"),
        ]:
            with self.decoder(probe={"streams": streams}):
                self.assert_code(
                    code, lambda: self.processor.normalize(b"0000ftypisom", "audio/mp4")
                )

    def test_malformed_probe_or_normalized_output_is_rejected(self):
        with patch(
            "app.audio.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, b"not-json"),
        ):
            self.assert_code(
                "invalid_or_corrupt_audio",
                lambda: self.processor.normalize(wav_bytes(pcm())),
            )
        with self.decoder(b"RIFFbroken"):
            self.assert_code(
                "invalid_normalized_audio",
                lambda: self.processor.normalize(wav_bytes(pcm())),
            )


class LanguageTests(unittest.TestCase):
    def test_all_seven_labels_map_but_always_require_confirmation(self):
        for code in SUPPORTED_LANGUAGES:
            with self.subTest(code=code):
                result = LanguageIdentifier(
                    Mock(classify=Mock(return_value=(code + ": test", 0.95)))
                ).detect(audio())
                self.assertEqual(result.language, code)
                self.assertTrue(result.needs_confirmation)
                self.assertFalse(result.needs_manual_selection)

    def test_low_confidence_and_unsupported_prediction_offer_manual_choice(self):
        for label, score, expected in [
            ("ta: Tamil", 0.4, "ta"),
            ("fr: French", 0.99, None),
        ]:
            result = LanguageIdentifier(
                Mock(classify=Mock(return_value=(label, score)))
            ).detect(audio())
            self.assertEqual(result.language, expected)
            self.assertTrue(result.needs_manual_selection)
            self.assertTrue(result.needs_confirmation)

    def test_invalid_score_is_not_a_success(self):
        for score in [math.nan, math.inf, -0.1, 1.1, None, "0.9"]:
            with self.subTest(score=score), self.assertRaises(LanguageIdUnavailable):
                LanguageIdentifier(
                    Mock(classify=Mock(return_value=("en: English", score)))
                ).detect(audio())

    def test_lid_uses_at_most_five_seconds_and_rejects_silent_window(self):
        classifier = Mock(classify=Mock(return_value=("en: English", 0.9)))
        lid = LanguageIdentifier(classifier)
        lid.detect(audio(6))
        self.assertEqual(len(classifier.classify.call_args.args[0]), 5 * 16000 * 2)
        with self.assertRaisesRegex(AudioError, "silent_or_too_quiet_audio"):
            lid.detect(audio(6, True))
        with self.assertRaisesRegex(AudioError, "language_sample_too_short"):
            lid.detect(audio(0.5))
        with self.assertRaisesRegex(AudioError, "language_id_requires_16khz_mono"):
            lid.detect(replace(audio(), channels=2))

    def test_cache_failure_never_downloads_or_requires_torch(self):
        with tempfile.TemporaryDirectory() as missing:
            with self.assertRaisesRegex(
                LanguageIdUnavailable, "verified_language_model_cache_required"
            ):
                SpeechBrainCPUClassifier.from_cache(missing)

    def test_selection_finds_speech_after_five_seconds_of_leading_silence(self):
        classifier = Mock(classify=Mock(return_value=("zh: Chinese", 0.9)))
        data = pcm(6, True) + pcm(1.5) + pcm(1, True)
        sample = NormalizedAudio(wav_bytes(data), data, 8.5, -20)
        result = LanguageIdentifier(classifier).detect(sample)
        selected = classifier.classify.call_args.args[0]
        self.assertGreaterEqual(len(selected), 16000 * 2)
        self.assertLess(len(selected), 2 * 16000 * 2)
        self.assertGreater(result.speech_seconds, 1)

    def test_close_runner_up_requires_manual_confirmation(self):
        class Ranked:
            def classify_ranked(self, pcm_s16le):
                return "zh: Chinese", 0.76, 0.2

        result = LanguageIdentifier(Ranked(), min_margin=0.6).detect(audio(1.2))
        self.assertTrue(result.needs_manual_selection)
        self.assertAlmostEqual(result.score_margin, 0.56)
        self.assertTrue(result.needs_confirmation)

    def test_ranked_supported_and_unsupported_labels_are_not_renormalized(self):
        class Ranked:
            label = "zh: Chinese"
            runner = 0.1

            def classify_ranked(self, pcm_s16le):
                return self.label, 0.9, self.runner

        classifier = Ranked()
        result = LanguageIdentifier(classifier).detect(audio(1.2))
        self.assertFalse(result.needs_manual_selection)
        self.assertEqual(result.runner_up_score, 0.1)
        classifier.label = "fr: French"
        result = LanguageIdentifier(classifier).detect(audio(1.2))
        self.assertIsNone(result.language)
        self.assertTrue(result.needs_manual_selection)
        classifier.runner = math.nan
        with self.assertRaises(LanguageIdUnavailable):
            LanguageIdentifier(classifier).detect(audio())

    def test_invalid_margin_is_rejected(self):
        for margin in [math.nan, -0.1, 1.1]:
            with self.assertRaises(ValueError):
                LanguageIdentifier(None, min_margin=margin)

    def test_detection_does_not_persist_but_confirmation_survives_service_recreation(
        self,
    ):
        store = MockSessions()
        preprocessor = Mock(normalize=Mock(return_value=audio()))
        identifier = LanguageIdentifier(
            Mock(classify=Mock(return_value=("zh: Chinese", 0.95)))
        )
        service = SessionLanguageService(preprocessor, identifier, store)
        result = service.detect_language(
            "fictional-session", b"fake-upload", "audio/webm"
        )
        self.assertTrue(result["needs_confirmation"])
        self.assertIsNone(store.state.language)
        self.assertEqual(store.writes, 0)
        service.confirm_language(
            "fictional-session", "zh", expected_language_revision=0
        )
        restored = SessionLanguageService(preprocessor, identifier, store)
        self.assertEqual(
            restored.sessions.get_language_state("fictional-session").language, "zh"
        )
        with self.assertRaises(LanguageConflict):
            restored.detect_language("fictional-session", b"other")

    def test_manual_selection_needs_no_audio_or_model(self):
        store = MockSessions()
        service = SessionLanguageService(None, None, store)
        result = service.confirm_language("fictional-session", "bn", source="manual")
        self.assertEqual((result.language, result.revision), ("bn", 1))

    def test_stale_selection_cannot_overwrite_a_confirmed_language(self):
        store = MockSessions()
        service = SessionLanguageService(None, None, store)
        service.confirm_language("fictional-session", "en")
        for revision in [0, None, True]:
            with self.assertRaises(LanguageConflict):
                service.confirm_language(
                    "fictional-session",
                    "ta",
                    expected_language_revision=revision,
                    source="manual",
                )
        self.assertEqual(store.state.language, "en")
        self.assertEqual(store.writes, 1)
        corrected = service.confirm_language(
            "fictional-session", "ta", expected_language_revision=1, source="manual"
        )
        self.assertEqual((corrected.language, corrected.revision), ("ta", 2))
        with self.assertRaises(InvalidLanguage):
            service.confirm_language(
                "fictional-session", "fr", expected_language_revision=2, source="manual"
            )

    def test_compare_and_set_race_is_propagated_without_false_success(self):
        store = MockSessions()
        store.compare_and_set_language = Mock(
            side_effect=LanguageConflict("concurrent_update")
        )
        with self.assertRaises(LanguageConflict):
            SessionLanguageService(None, None, store).confirm_language(
                "fictional-session", "en"
            )
        self.assertIsNone(store.state.language)
