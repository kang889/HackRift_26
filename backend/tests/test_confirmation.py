"""Shared confirmation wording, and the gateway's in-call back-translation."""

import unittest

from app.confirmation import answer_summary, fill, prepare_english
from app.inference.types import InferenceFailure
from tests.test_ai_service import AUDIO_B64, QUESTION, SESSION, Harness

TEMPLATE = "I understood: {answer}. Is that correct?"
SPEC = {
    "template": TEMPLATE,
    "labels": [
        {"name": "allergen", "label": "Allergy"},
        {"name": "reaction", "label": "Reaction"},
    ],
    "required": ["allergen"],
}
EXPECTED = "I understood: Allergy: penicillin; Reaction: a rash. Is that correct?"


def present(value):
    return {"value": value, "evidence": value, "assertion": "present"}


class WordingTests(unittest.TestCase):
    def test_summary_shows_every_assertion_in_question_order(self):
        fields = {
            "a": present("penicillin"),
            "b": {"value": None, "evidence": "", "assertion": "absent"},
            "c": {"value": None, "evidence": "", "assertion": "unknown"},
            "d": {"value": None, "evidence": "", "assertion": "declined"},
            "e": {"value": None, "evidence": "", "assertion": "insufficient_detail"},
        }
        labels = [(n, n.upper()) for n in "abcdef"]
        self.assertEqual(
            answer_summary(fields, labels),
            "A: penicillin; B: none; C: not known; D: declined; "
            "E: not provided; F: not provided",
        )
        self.assertIsNone(answer_summary({}, labels))

    def test_fill_never_evaluates_format_fields(self):
        self.assertEqual(
            fill("x {answer.__class__} {answer}", "y"), "x {answer.__class__} y"
        )

    def test_prepare_skips_when_r1_would_clarify(self):
        fields = {"reaction": present("a rash")}
        self.assertIsNone(prepare_english(SPEC, fields, "e", "n"))
        no_required = {**SPEC, "required": []}
        self.assertEqual(
            prepare_english(no_required, fields, "e", "n"),
            "I understood: Allergy: not provided; Reaction: a rash. Is that correct?",
        )


class GatewayTests(unittest.TestCase):
    def infer(self, h, session=SESSION, spec=SPEC):
        body = {"audio_base64": AUDIO_B64, "session": session, "question": QUESTION}
        if spec is not None:
            body["confirmation"] = spec
        return h.json("POST", "/v1/answers/infer", body)

    def test_back_translates_the_filled_sentence_in_the_same_call(self):
        h = Harness()
        status, _, body = self.infer(h)
        self.assertEqual(status, 200)
        self.assertEqual(
            body["confirmation"],
            {
                "english": EXPECTED,
                "text": "你报告了对青霉素过敏。是这样吗？",
                "language": "zh",
            },
        )
        h.translator.to_native.assert_called_once_with(EXPECTED, "zh")
        self.assertIn("confirmation", body["latencies"])
        self.assertFalse(body["patient_confirmed"])

    def test_without_spec_nothing_extra_is_translated(self):
        h = Harness()
        _, _, body = self.infer(h, spec=None)
        self.assertIsNone(body["confirmation"])
        h.translator.to_native.assert_not_called()

    def test_failure_or_english_returns_no_confirmation_but_keeps_the_answer(self):
        h = Harness()
        h.translator.to_native.side_effect = InferenceFailure(
            "translator", "translator_timeout"
        )
        status, _, body = self.infer(h)
        self.assertEqual((status, body["status"]), (200, "provisional"))
        self.assertIsNone(body["confirmation"])
        h = Harness()
        _, _, body = self.infer(h, session={**SESSION, "language": "en"})
        self.assertIsNone(body["confirmation"])
        h.translator.to_native.assert_not_called()

    def test_template_must_contain_the_answer_slot(self):
        status, _, _ = self.infer(Harness(), spec={**SPEC, "template": "Is it ok?"})
        self.assertEqual(status, 422)
