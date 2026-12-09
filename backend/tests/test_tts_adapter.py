"""R2-06 standalone Azure TTS adapter tests with mocked Azure responses only.

No network, credentials, GPU or deployment. Covers language mapping, audio output,
empty input, authentication failure, timeout, caching policy and text fallback.
"""

import http.client
import unittest
from unittest.mock import Mock, patch

from app.inference.tts import (
    CONTENT_TYPE,
    MESSAGE_KINDS,
    VOICES,
    AzureSpeechClient,
    AzureTtsAdapter,
)
from app.inference.types import InferenceFailure
from app.language_id import SUPPORTED_LANGUAGES

AUDIO = b"ID3fictional-mp3-bytes"


def ok_client():
    """A client that returns fixed fictional audio without touching the network."""
    return Mock(synthesize=Mock(return_value=AUDIO))


class VoiceMappingTests(unittest.TestCase):
    def test_every_supported_language_maps_to_a_distinct_configured_voice(self):
        self.assertEqual(set(VOICES), set(SUPPORTED_LANGUAGES))
        voices = [voice for voice, _ in VOICES.values()]
        self.assertEqual(len(voices), len(set(voices)))
        for language, (voice, locale) in VOICES.items():
            self.assertTrue(voice.endswith("Neural"), language)
            self.assertIn("-", locale)

    def test_voice_for_returns_mapping_and_rejects_unknown(self):
        adapter = AzureTtsAdapter(ok_client())
        self.assertEqual(adapter.voice_for("en"), VOICES["en"])
        with self.assertRaisesRegex(InferenceFailure, "tts_unsupported_language"):
            adapter.voice_for("fr")


class SynthesisTests(unittest.TestCase):
    def test_returns_browser_audio_with_content_type_metadata(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client)
        result = adapter.synthesize("What is your main concern?", "en")
        self.assertEqual(result.audio, AUDIO)
        self.assertEqual(result.content_type, CONTENT_TYPE)
        self.assertEqual((result.voice, result.locale), VOICES["en"])
        self.assertEqual(result.language, "en")
        self.assertFalse(result.cached)
        client.synthesize.assert_called_once_with(
            "What is your main concern?", VOICES["en"][0], VOICES["en"][1]
        )

    def test_all_seven_target_languages_use_configured_voices(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client)
        for language in SUPPORTED_LANGUAGES:
            with self.subTest(language=language):
                result = adapter.synthesize("fictional prompt text", language)
                self.assertEqual((result.voice, result.locale), VOICES[language])
                self.assertEqual(result.audio, AUDIO)

    def test_all_message_kinds_are_supported(self):
        adapter = AzureTtsAdapter(ok_client())
        for kind in MESSAGE_KINDS:
            with self.subTest(kind=kind):
                result = adapter.synthesize("fictional text", "en", kind)
                self.assertEqual(result.kind, kind)

    def test_empty_and_overlong_text_rejected_without_network_call(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client, max_text=20)
        for text in ("", "   ", None):
            with self.assertRaisesRegex(InferenceFailure, "tts_empty_text"):
                adapter.synthesize(text, "en")
        with self.assertRaisesRegex(InferenceFailure, "tts_text_too_long"):
            adapter.synthesize("x" * 21, "en")
        client.synthesize.assert_not_called()

    def test_unknown_message_kind_rejected(self):
        with self.assertRaisesRegex(InferenceFailure, "tts_unsupported_message_kind"):
            AzureTtsAdapter(ok_client()).synthesize("text", "en", "diagnosis")

    def test_synthesis_failure_propagates_for_displayed_text_fallback(self):
        # On TTS failure the caller keeps the displayed text; the adapter raises.
        client = Mock(
            synthesize=Mock(side_effect=InferenceFailure("tts", "tts_synthesis_failed"))
        )
        adapter = AzureTtsAdapter(client)
        with self.assertRaisesRegex(InferenceFailure, "tts_synthesis_failed"):
            adapter.synthesize("fictional prompt", "zh")


class CacheTests(unittest.TestCase):
    def test_static_questionnaire_prompts_are_cached_by_prompt_id(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client)
        first = adapter.synthesize(
            "question text", "en", "questionnaire", prompt_id="q1"
        )
        second = adapter.synthesize(
            "question text", "en", "questionnaire", prompt_id="q1"
        )
        self.assertFalse(first.cached)
        self.assertTrue(second.cached)
        self.assertEqual(second.audio, AUDIO)
        client.synthesize.assert_called_once()

    def test_patient_specific_messages_are_never_cached(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client)
        for kind in ("confirmation", "clarification"):
            client.synthesize.reset_mock()
            adapter.synthesize("patient text", "en", kind, prompt_id="p1")
            adapter.synthesize("patient text", "en", kind, prompt_id="p1")
            self.assertEqual(client.synthesize.call_count, 2)

    def test_questionnaire_without_prompt_id_is_not_cached(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client)
        adapter.synthesize("question text", "en", "questionnaire")
        adapter.synthesize("question text", "en", "questionnaire")
        self.assertEqual(client.synthesize.call_count, 2)

    def test_revised_wording_under_same_prompt_id_is_resynthesized(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client)
        adapter.synthesize("Old wording", "en", "questionnaire", prompt_id="q1")
        result = adapter.synthesize(
            "New wording", "en", "questionnaire", prompt_id="q1"
        )
        self.assertFalse(result.cached)
        self.assertEqual(client.synthesize.call_count, 2)

    def test_cache_is_bounded_and_evicts_oldest(self):
        client = ok_client()
        adapter = AzureTtsAdapter(client, cache_entries=1)
        adapter.synthesize("a", "en", "questionnaire", prompt_id="q1")
        adapter.synthesize("b", "en", "questionnaire", prompt_id="q2")
        # q1 evicted: a fresh synthesis is required (3 total so far).
        adapter.synthesize("a", "en", "questionnaire", prompt_id="q1")
        self.assertEqual(client.synthesize.call_count, 3)


class SpeechClientTests(unittest.TestCase):
    def _connection(self, exchanges):
        """Build a fake HTTPSConnection returning queued (status, body) pairs."""
        connection = Mock()
        responses = []
        for status, body in exchanges:
            reply = Mock()
            reply.status = status
            reply.read.return_value = body
            reply.getheaders.return_value = []
            responses.append(reply)
        connection.getresponse.side_effect = responses
        return connection

    def test_missing_or_invalid_configuration_raises_without_request(self):
        client = AzureSpeechClient()
        with patch.dict(
            "os.environ", {"SPEECH_KEY": "", "SPEECH_REGION": ""}, clear=True
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_configuration_error"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")

    def test_token_exchange_then_synthesis_returns_audio(self):
        client = AzureSpeechClient()
        connection = self._connection([(200, b"fake-token"), (200, AUDIO)])
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            audio = client.synthesize("text", "en-SG-LunaNeural", "en-SG")
        self.assertEqual(audio, AUDIO)
        self.assertEqual(connection.request.call_count, 2)
        # SSML carries the voice and locale; credentials are never in the body.
        body = connection.request.call_args.args[2].decode("utf-8")
        self.assertIn("en-SG-LunaNeural", body)
        self.assertIn("en-SG", body)

    def test_token_authentication_failure_raises(self):
        client = AzureSpeechClient()
        connection = self._connection([(401, b"")])
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "bad", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_authentication_failed"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")

    def test_token_exchange_network_errors_map_to_safe_codes(self):
        # Regression: token-request failures must not escape as raw exceptions.
        for failure, code in [
            (TimeoutError(), "tts_timeout"),
            (OSError("private detail"), "tts_request_failed"),
        ]:
            client = AzureSpeechClient()
            connection = Mock()
            connection.request.side_effect = failure
            with (
                patch.dict(
                    "os.environ",
                    {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                    clear=True,
                ),
                patch(
                    "app.inference.tts.http.client.HTTPSConnection",
                    return_value=connection,
                ),
                self.subTest(code=code),
                self.assertRaisesRegex(InferenceFailure, code),
            ):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")

    def test_synthesis_authentication_failure_clears_token(self):
        client = AzureSpeechClient()
        connection = self._connection([(200, b"token"), (403, b"")])
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_authentication_failed"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")
        self.assertIsNone(client._token)

    def test_synthesis_timeout_maps_to_tts_timeout(self):
        client = AzureSpeechClient()
        connection = Mock()
        connection.getresponse.side_effect = [
            Mock(
                status=200,
                read=Mock(return_value=b"token"),
                getheaders=Mock(return_value=[]),
            )
        ]
        # Second request (synthesis) raises a socket timeout.
        connection.request.side_effect = [None, TimeoutError()]
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_timeout"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")

    def test_synthesis_http_failure_maps_to_synthesis_failed(self):
        client = AzureSpeechClient()
        connection = self._connection([(200, b"token"), (500, b"")])
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_synthesis_failed"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")

    def test_empty_audio_response_rejected(self):
        client = AzureSpeechClient()
        connection = self._connection([(200, b"token"), (200, b"")])
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_invalid_audio"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")

    def test_request_connection_failure_maps_to_request_failed(self):
        client = AzureSpeechClient()
        connection = Mock()
        connection.getresponse.side_effect = [
            Mock(
                status=200,
                read=Mock(return_value=b"token"),
                getheaders=Mock(return_value=[]),
            )
        ]
        connection.request.side_effect = [None, http.client.HTTPException()]
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "southeastasia"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ),
        ):
            with self.assertRaisesRegex(InferenceFailure, "tts_request_failed"):
                client.synthesize("text", "en-SG-LunaNeural", "en-SG")


if __name__ == "__main__":
    unittest.main()


class SpeechKeepAliveTests(unittest.TestCase):
    def test_token_and_synthesis_reuse_kept_alive_connections(self):
        replies = []
        for body in (b"fake-token", AUDIO, AUDIO):
            reply = Mock(status=200, will_close=False)
            reply.read.return_value = body
            reply.getheaders.return_value = []
            reply.isclosed.return_value = True
            replies.append(reply)
        connection = Mock()
        connection.getresponse.side_effect = replies
        client = AzureSpeechClient()
        with (
            patch.dict(
                "os.environ",
                {"SPEECH_KEY": "fictional", "SPEECH_REGION": "japaneast"},
                clear=True,
            ),
            patch(
                "app.inference.tts.http.client.HTTPSConnection",
                return_value=connection,
            ) as connect,
        ):
            client.synthesize("one", "en-SG-LunaNeural", "en-SG")
            client.synthesize("two", "en-SG-LunaNeural", "en-SG")
        # One connection per host (token, synthesis); the second call reuses both.
        self.assertEqual(connect.call_count, 2)
        self.assertEqual(connection.request.call_count, 3)
        connection.close.assert_not_called()
