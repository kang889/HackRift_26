"""R2-05 standalone adapters and failure paths, without network/model dependencies."""

import io
import json
import unittest
import wave
from dataclasses import asdict
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from app.audio import NormalizedAudio
from app.inference.pipeline import ProvisionalInferenceService
from app.inference.qwen import LlamaChatClient, QwenInterpretationAdapter
from app.inference.runtime import CachedInferenceRuntime
from app.inference.translator import AzureTranslatorAdapter
from app.inference.types import (
    DEFAULT_QWEN_MODEL,
    ExpectedField,
    InferenceFailure,
    QuestionContext,
)
from app.inference.whisper import WhisperAdapter, WhisperProcess
from app.language_id import SessionLanguageState


def fixture():
    pcm = b"\x00\x10" * 16000
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return NormalizedAudio(stream.getvalue(), pcm, 1, -18)


def azure_client():
    """Validated Translator settings stand-in (no secret, no network)."""
    return Mock(
        host="api.cognitive.microsofttranslator.com",
        path="/translate",
        key="fictional-key",
        region="global",
    )


def azure_connection(target, text):
    """Fake HTTPSConnection returning one Azure v3 translation."""
    connection = Mock()
    reply = connection.getresponse.return_value
    reply.status = 200
    reply.getheaders.return_value = []
    reply.read.return_value = json.dumps(
        [{"translations": [{"to": target, "text": text}]}]
    ).encode()
    return connection


def value(text, evidence, assertion="present"):
    return {"value": text, "evidence": evidence, "assertion": assertion}


def response(fields, *, hedge=None, finish="stop"):
    return {
        "output": json.dumps(
            {
                "fields": fields,
                "uncertainty": {"explicit": hedge is not None, "evidence": hedge or ""},
            }
        ),
        "finish_reason": finish,
        "thinking": False,
    }


MEDICATION = QuestionContext(
    "medicines",
    "Which medicine, dose and frequency?",
    (
        ExpectedField(
            "medication_class", "Reported form or generic class", "medication_class"
        ),
        ExpectedField(
            "medication_name", "Specific name, not the generic form", "medication_name"
        ),
        ExpectedField("dosage", "Amount and measurement unit", "dose"),
        ExpectedField("frequency", "How often used", "frequency"),
    ),
)
FEVER = QuestionContext(
    "fever",
    "Do you have a fever?",
    (ExpectedField("fever", "Presence or explicit denial of fever", "boolean"),),
)


class WhisperTests(unittest.TestCase):
    def test_confirmed_language_and_native_transcript_metadata(self):
        engine = Mock(
            transcribe=Mock(
                return_value={
                    "text": " 我没有发烧。 ",
                    "language": "zh",
                    "duration": 1.0,
                    "segments": [{"start": 0.0, "end": 1.0}],
                }
            )
        )
        result = WhisperAdapter(engine).transcribe(fixture(), "zh")
        self.assertEqual(result.text, "我没有发烧。")
        self.assertEqual(result.metadata["compute_type"], "float16")
        engine.transcribe.assert_called_once_with(fixture().wav_bytes, "zh", 30)

    def test_empty_audio_transcript_failure_and_timeout(self):
        engine = Mock()
        adapter = WhisperAdapter(engine)
        with self.assertRaisesRegex(InferenceFailure, "empty_audio"):
            adapter.transcribe(NormalizedAudio(b"", b"", 0, -99), "en")
        engine.transcribe.assert_not_called()
        engine.transcribe.return_value = {"text": "   "}
        with self.assertRaisesRegex(InferenceFailure, "empty_transcript"):
            adapter.transcribe(fixture(), "en")
        for failure, expected in [
            (RuntimeError("private details"), "whisper_failed"),
            (TimeoutError(), "whisper_timeout"),
        ]:
            engine.transcribe.side_effect = failure
            with self.assertRaisesRegex(InferenceFailure, expected):
                adapter.transcribe(fixture(), "en")
        with self.assertRaisesRegex(InferenceFailure, "confirmed_language_required"):
            adapter.transcribe(fixture(), None)

    def test_worker_timeout_terminates_inference_and_requires_explicit_restart(self):
        worker = WhisperProcess("/not-downloaded")
        process = Mock()
        process.is_alive.side_effect = [True, True, False]
        connection = Mock()
        connection.poll.return_value = False
        worker.process, worker.connection = process, connection
        with self.assertRaisesRegex(InferenceFailure, "whisper_timeout"):
            worker.transcribe(b"test", "en", 0.01)
        process.terminate.assert_called_once()
        connection.close.assert_called_once()
        self.assertIsNone(worker.process)
        with self.assertRaisesRegex(InferenceFailure, "whisper_worker_unavailable"):
            worker.transcribe(b"test", "en", 0.01)

    def test_failed_worker_pipe_is_closed(self):
        worker = WhisperProcess("/not-downloaded")
        worker.process, worker.connection = Mock(), Mock()
        worker.connection.send.side_effect = BrokenPipeError()
        worker.process.is_alive.side_effect = [True, True, False]
        with self.assertRaisesRegex(InferenceFailure, "whisper_worker_failed"):
            worker.transcribe(b"test", "en", 1)
        self.assertIsNone(worker.process)


class TranslatorTests(unittest.TestCase):
    def test_english_bypass_needs_no_credentials_and_preserves_text(self):
        factory = Mock(side_effect=AssertionError("Must not read secret"))
        adapter = AzureTranslatorAdapter(client_factory=factory)
        for operation in [adapter.to_english, adapter.to_native]:
            result = operation("I don't take medicine.", "en")
            self.assertEqual(result.text, result.original_text)
            self.assertTrue(result.metadata["bypassed"])
        factory.assert_not_called()

    def test_forward_uses_client_endpoint_and_retains_native_original(self):
        connection = azure_connection("en", "No fever.")
        with patch(
            "app.inference.translator.http.client.HTTPSConnection",
            return_value=connection,
        ) as connect:
            result = AzureTranslatorAdapter(azure_client()).to_english(
                "没有发烧。", "zh"
            )
        self.assertEqual(
            (result.original_text, result.text), ("没有发烧。", "No fever.")
        )
        connect.assert_called_once_with(
            "api.cognitive.microsofttranslator.com", timeout=12
        )
        method, path, body, headers = connection.request.call_args.args
        query = parse_qs(urlsplit(path).query)
        self.assertEqual((query["from"], query["to"]), (["zh-Hans"], ["en"]))
        self.assertEqual(json.loads(body), [{"Text": "没有发烧。"}])
        self.assertEqual(headers["Ocp-Apim-Subscription-Key"], "fictional-key")

    def test_forward_failures_have_no_fallback(self):
        for setup, code in [
            (
                lambda c: setattr(c.getresponse.return_value, "status", 401),
                "translator_http_failure",
            ),
            (
                lambda c: setattr(c.request, "side_effect", TimeoutError()),
                "translator_timeout",
            ),
            (
                lambda c: setattr(c.request, "side_effect", OSError("down")),
                "translator_request_failed",
            ),
            (
                lambda c: c.getresponse.return_value.read.configure_mock(
                    return_value=b'[{"translations":[{"to":"en","text":""}]}]'
                ),
                "invalid_translation_response",
            ),
        ]:
            connection = azure_connection("en", "x")
            setup(connection)
            with (
                self.subTest(code=code),
                patch(
                    "app.inference.translator.http.client.HTTPSConnection",
                    return_value=connection,
                ),
                self.assertRaisesRegex(InferenceFailure, code),
            ):
                AzureTranslatorAdapter(azure_client()).to_english("测试", "zh")

    def test_keep_alive_reuses_one_azure_connection(self):
        connection = azure_connection("en", "No fever.")
        reply = connection.getresponse.return_value
        reply.will_close = False
        reply.isclosed.return_value = True
        with patch(
            "app.inference.translator.http.client.HTTPSConnection",
            return_value=connection,
        ) as connect:
            adapter = AzureTranslatorAdapter(azure_client())
            adapter.to_english("没有发烧。", "zh")
            adapter.to_english("没有发烧。", "zh")
        connect.assert_called_once()
        connection.close.assert_not_called()

    def test_reverse_all_supported_mappings_and_no_redirect_following(self):
        client = Mock(
            host="api.cognitive.microsofttranslator.com",
            path="/translate",
            key="fictional-key",
            region="global",
        )
        for language, target in [
            ("zh", "zh-Hans"),
            ("ms", "ms"),
            ("ta", "ta"),
            ("bn", "bn"),
            ("tl", "fil"),
            ("id", "id"),
        ]:
            connection = azure_connection(target, "fictional translated text")
            with patch(
                "app.inference.translator.http.client.HTTPSConnection",
                return_value=connection,
            ):
                result = AzureTranslatorAdapter(client).to_native(
                    "You reported no fever.", language
                )
            query = parse_qs(urlsplit(connection.request.call_args.args[1]).query)
            self.assertEqual((query["from"], query["to"]), (["en"], [target]))
            self.assertEqual(result.original_text, "You reported no fever.")
            connection.close.assert_called_once()
        connection.getresponse.return_value.status = 302
        with patch(
            "app.inference.translator.http.client.HTTPSConnection",
            return_value=connection,
        ):
            with self.assertRaisesRegex(InferenceFailure, "translator_http_failure"):
                AzureTranslatorAdapter(client).to_native("No fever", "ta")

    def test_reverse_timeout_and_bad_target_response(self):
        client = Mock(
            host="api.cognitive.microsofttranslator.com",
            path="/translate",
            key="fictional-key",
            region="global",
        )
        connection = Mock()
        with patch(
            "app.inference.translator.http.client.HTTPSConnection",
            return_value=connection,
        ):
            connection.request.side_effect = TimeoutError()
            with self.assertRaisesRegex(InferenceFailure, "translator_timeout"):
                AzureTranslatorAdapter(client).to_native("No fever", "ta")
            connection.request.side_effect = None
            connection.getresponse.return_value.status = 200
            connection.getresponse.return_value.getheaders.return_value = []
            connection.getresponse.return_value.read.return_value = (
                b'[{"translations":[{"to":"en","text":"wrong target"}]}]'
            )
            with self.assertRaisesRegex(
                InferenceFailure, "invalid_translation_response"
            ):
                AzureTranslatorAdapter(client).to_native("No fever", "ta")

    def test_empty_and_unsupported_inputs_never_translate(self):
        factory = Mock()
        adapter = AzureTranslatorAdapter(client_factory=factory)
        for text, code in [("", "en"), ("x", "fr"), ("x" * 4001, "en")]:
            with self.assertRaises(InferenceFailure):
                adapter.to_english(text, code)
        factory.assert_not_called()


class QwenTests(unittest.TestCase):
    def test_partial_drug_name_and_clipped_negative_evidence_are_flagged(self):
        question = QuestionContext(
            "medicine",
            "Which medicine?",
            (
                ExpectedField(
                    "medication_name", "Specific medicine name", "medication_name"
                ),
            ),
        )
        client = Mock(
            complete=Mock(
                return_value=response(
                    {
                        "medication_name": value("metform", "I take metformin."),
                    }
                )
            )
        )
        result = QwenInterpretationAdapter(client).interpret(
            "I take metformin.", question
        )
        self.assertIn(
            "medication_name:value_not_supported_without_reinterpretation",
            result.issues,
        )
        client.complete.return_value = response(
            {"fever": value("fever", "have a fever")}
        )
        result = QwenInterpretationAdapter(client).interpret(
            "I don't have a fever.", FEVER
        )
        self.assertIn("fever:evidence_omits_source_negation", result.issues)

    def test_no_known_allergies_is_not_unknown_and_dose_changes_are_flagged(self):
        question = QuestionContext(
            "allergy",
            "Known drug allergies?",
            (ExpectedField("allergen", "Known drug allergies", "allergen"),),
        )
        source = "I don't know of any allergies."
        client = Mock(
            complete=Mock(
                return_value=response(
                    {
                        "allergen": value(None, source, "unknown"),
                    }
                )
            )
        )
        self.assertTrue(
            QwenInterpretationAdapter(client).interpret(source, question).issues
        )
        client.complete.return_value = response(
            {"allergen": value(None, source, "absent")}
        )
        self.assertEqual(
            QwenInterpretationAdapter(client).interpret(source, question).issues, ()
        )
        question = QuestionContext(
            "dose", "What dose?", (ExpectedField("dosage", "Amount and unit", "dose"),)
        )
        client.complete.return_value = response(
            {"dosage": value("5000 mg", "I take 500 mg.")}
        )
        self.assertTrue(
            QwenInterpretationAdapter(client)
            .interpret("I take 500 mg.", question)
            .issues
        )

    def test_separated_class_unknown_name_missing_dose_and_frequency(self):
        source = "I take tablets every morning, but I don't know their name."
        fields = {
            "medication_class": value("tablets", "I take tablets every morning"),
            "medication_name": value(None, "I don't know their name.", "unknown"),
            "dosage": value(None, "", "insufficient_detail"),
            "frequency": value("every morning", "I take tablets every morning"),
        }
        client = Mock(complete=Mock(return_value=response(fields)))
        result = QwenInterpretationAdapter(client).interpret(source, MEDICATION)
        self.assertEqual(result.issues, ())
        self.assertEqual(result.fields["medication_name"]["assertion"], "unknown")
        payload = client.complete.call_args.args[0]
        self.assertEqual(payload["model"], DEFAULT_QWEN_MODEL)
        self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
        self.assertEqual(payload["response_format"]["type"], "json_object")
        self.assertIn(source, payload["messages"][1]["content"])
        self.assertTrue(asdict(result)["provisional"])

    def test_negation_uncertainty_and_decline_are_distinct(self):
        client = Mock()
        adapter = QwenInterpretationAdapter(client)
        source = "I don't have a fever."
        client.complete.return_value = response(
            {"fever": value(None, source, "absent")}
        )
        self.assertEqual(adapter.interpret(source, FEVER).issues, ())
        client.complete.return_value = response({"fever": value(source, source)})
        self.assertIn(
            "fever:present_conflicts_with_explicit_negative",
            adapter.interpret(source, FEVER).issues,
        )
        source = "I might have a fever."
        client.complete.return_value = response(
            {"fever": value("a fever", source)}, hedge=source
        )
        self.assertEqual(adapter.interpret(source, FEVER).issues, ())
        client.complete.return_value = response({"fever": value("a fever", source)})
        self.assertIn(
            "uncertainty:lost_or_inconsistent_hedge",
            adapter.interpret(source, FEVER).issues,
        )
        source = "I prefer not to discuss my fever."
        client.complete.return_value = response(
            {"fever": value(None, source, "declined")}
        )
        self.assertEqual(adapter.interpret(source, FEVER).issues, ())

    def test_medication_dose_name_and_scope_are_not_silently_corrected(self):
        source = "I take metfarmin twice a day."
        fields = {
            "medication_class": value(None, "", "insufficient_detail"),
            "medication_name": value("metformin", source),
            "dosage": value("twice a day", source),
            "frequency": value("twice a day", source),
        }
        result = QwenInterpretationAdapter(
            Mock(complete=Mock(return_value=response(fields)))
        ).interpret(source, MEDICATION)
        self.assertIn(
            "medication_name:value_not_supported_without_reinterpretation",
            result.issues,
        )
        self.assertIn(
            "dosage:dose_requires_amount_and_unit_not_frequency", result.issues
        )
        self.assertEqual(
            result.fields["medication_name"]["value"], "metformin"
        )  # Flag, don't rewrite.

    def test_missing_information_cannot_be_absent_or_invented(self):
        client = Mock(
            complete=Mock(return_value=response({"fever": value(None, "", "absent")}))
        )
        result = QwenInterpretationAdapter(client).interpret("My knee hurts.", FEVER)
        self.assertIn("fever:absence_not_supported_or_scope_unclear", result.issues)
        client.complete.return_value = response(
            {"fever": value("no", "invented quote")}
        )
        self.assertIn(
            "fever:evidence_not_verbatim",
            QwenInterpretationAdapter(client).interpret("My knee hurts.", FEVER).issues,
        )

    def test_malformed_duplicate_extra_fields_and_invalid_enum_are_rejected(self):
        client = Mock()
        for output in [
            "```json\n{}\n```",
            "not JSON",
            "[]",
            '{"fields":{},"fields":{},"uncertainty":{}}',
            json.dumps(
                {
                    "fields": {"fever": value(None, "", "invented")},
                    "uncertainty": {"explicit": False, "evidence": ""},
                }
            ),
        ]:
            with (
                self.subTest(output=output),
                self.assertRaisesRegex(InferenceFailure, "malformed_model_output"),
            ):
                client.complete.return_value = {
                    "output": output,
                    "finish_reason": "stop",
                }
                QwenInterpretationAdapter(client).interpret("No fever.", FEVER)

    def test_thinking_and_truncated_output_are_failures(self):
        client = Mock()
        for reply, code in [
            (
                {"output": "<think>private reasoning</think>", "finish_reason": "stop"},
                "thinking_output_rejected",
            ),
            (
                response(
                    {"fever": value(None, "No fever.", "absent")}, finish="length"
                ),
                "incomplete_model_output",
            ),
        ]:
            client.complete.return_value = reply
            with self.assertRaisesRegex(InferenceFailure, code):
                QwenInterpretationAdapter(client).interpret("No fever.", FEVER)

    def test_model_id_configuration_does_not_load_any_model(self):
        client = Mock(
            complete=Mock(
                return_value=response({"fever": value(None, "No fever.", "absent")})
            )
        )
        QwenInterpretationAdapter(
            client, model_id="future-explicitly-configured-alias"
        ).interpret("No fever.", FEVER)
        self.assertEqual(
            client.complete.call_args.args[0]["model"],
            "future-explicitly-configured-alias",
        )

    def test_http_timeout_invokes_managed_process_stop(self):
        connection, stop = Mock(), Mock()
        connection.request.side_effect = TimeoutError()
        with patch(
            "app.inference.qwen.http.client.HTTPConnection", return_value=connection
        ):
            with self.assertRaisesRegex(InferenceFailure, "qwen_timeout"):
                LlamaChatClient(on_timeout=stop).complete({})
        stop.assert_called_once()
        connection.close.assert_called_once()


class PipelineTests(unittest.TestCase):
    def service(self, output=None):
        whisper = WhisperAdapter(
            Mock(transcribe=Mock(return_value={"text": "No fever."}))
        )
        translator = AzureTranslatorAdapter(
            client_factory=Mock(side_effect=AssertionError("English bypass"))
        )
        client = Mock(
            complete=Mock(
                return_value=output
                or response({"fever": value(None, "No fever.", "absent")})
            )
        )
        return ProvisionalInferenceService(
            whisper, translator, QwenInterpretationAdapter(client)
        ), client

    def test_success_is_serialized_as_provisional_never_confirmed_or_saved(self):
        service, client = self.service()
        result = service.process(
            fixture(), SessionLanguageState("fictional", "en", 1, "manual"), FEVER
        )
        data = asdict(result)
        self.assertEqual(result.status, "provisional")
        self.assertEqual(
            (result.native_transcript, result.english_translation),
            ("No fever.", "No fever."),
        )
        self.assertFalse(data["patient_confirmed"] or data["accepted_record"])
        self.assertTrue(data["requires_confirmation"])
        self.assertEqual(
            set(result.latencies), {"whisper", "translator", "qwen", "total"}
        )
        client.complete.assert_called_once()

    def test_translation_failure_preserves_native_without_qwen_or_fallback(self):
        service, client = self.service()
        service.translator = Mock(
            to_english=Mock(
                side_effect=InferenceFailure("translator", "translator_timeout")
            )
        )
        result = service.process(
            fixture(), SessionLanguageState("fictional", "zh", 1, "manual"), FEVER
        )
        self.assertEqual(result.status, "error")
        self.assertEqual(result.native_transcript, "No fever.")
        self.assertIsNone(result.english_translation)
        client.complete.assert_not_called()

    def test_empty_transcript_malformed_model_and_missing_are_unresolved(self):
        session = SessionLanguageState("fictional", "en", 1, "manual")
        service, client = self.service()
        service.whisper.engine.transcribe.return_value = {"text": ""}
        self.assertEqual(
            service.process(fixture(), session, FEVER).status, "unresolved"
        )
        client.complete.assert_not_called()
        for reply in [
            {"output": "not JSON", "finish_reason": "stop"},
            response({"fever": value(None, "", "insufficient_detail")}),
        ]:
            service, _ = self.service(reply)
            self.assertEqual(
                service.process(fixture(), session, FEVER).status, "unresolved"
            )

    def test_unconfirmed_session_and_unexpected_errors_cannot_succeed(self):
        service, client = self.service()
        self.assertEqual(
            service.process(fixture(), SessionLanguageState("fictional"), FEVER).status,
            "error",
        )
        client.complete.assert_not_called()
        service.whisper.transcribe = Mock(
            side_effect=RuntimeError("SECRET never exposed")
        )
        result = service.process(
            fixture(), SessionLanguageState("fictional", "en", 1), FEVER
        )
        self.assertEqual(result.errors[0]["code"], "inference_service_failed")
        self.assertNotIn("SECRET", repr(result))

    def test_missing_cached_models_fail_before_any_process_or_download(self):
        with patch("app.inference.runtime.subprocess.Popen") as process:
            with self.assertRaisesRegex(
                InferenceFailure, "verified_cached_models_required"
            ):
                CachedInferenceRuntime(model_root="/does-not-exist").start()
            process.assert_not_called()
