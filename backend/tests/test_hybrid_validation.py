"""Regression tests for the observed R2-03B medical-state and role failures."""

import json
import unittest

from benchmarks.r2_03c.numbers import measurements
from benchmarks.r2_03c.templates import clarification, summary
from benchmarks.r2_03c.translator import endpoint_parts
from benchmarks.r2_03c.validation import validate


def document(fields, explicit=False, hedge=""):
    return json.dumps(
        {"fields": fields, "uncertainty": {"explicit": explicit, "evidence": hedge}}
    )


def field(value, assertion, evidence):
    return {"value": value, "assertion": assertion, "evidence": evidence}


class HybridValidationTests(unittest.TestCase):
    def test_one_field_negative_does_not_negate_another_positive(self):
        text = "I take no regular medicines and I am allergic to aspirin."
        obj = document(
            {
                "regular_medicines": field(None, "absent", text),
                "known_drug_allergies": field("aspirin", "present", text),
            }
        )
        self.assertTrue(validate(obj, list(json.loads(obj)["fields"]), text)["valid"])

    def test_unknown_is_not_absence(self):
        text = "I don't know the dose."
        bad = document({"dose": field(None, "absent", text)})
        good = document({"dose": field(None, "unknown", text)})
        self.assertFalse(validate(bad, ["dose"], text)["valid"])
        self.assertTrue(validate(good, ["dose"], text)["valid"])

    def test_missing_is_not_unknown_or_absence(self):
        text = "Dose not provided."
        for assertion in ("unknown", "absent"):
            self.assertFalse(
                validate(
                    document({"dose": field(None, assertion, text)}), ["dose"], text
                )["valid"]
            )

    def test_negative_contractions_and_no_known_allergies(self):
        for text in ("I haven't had a cough.", "I don't have a cough."):
            result = validate(
                document({"cough": field(None, "absent", text)}), ["cough"], text
            )
            self.assertTrue(result["valid"])
        for text in (
            "I have no known drug allergies.",
            "I don't know of any allergies.",
        ):
            result = validate(
                document({"known_drug_allergies": field(None, "absent", text)}),
                ["known_drug_allergies"],
                text,
            )
            self.assertTrue(result["valid"])

    def test_frequency_cannot_be_a_dose(self):
        for value in ("every day", "several tablets"):
            source = "I take several tablets every day."
            result = validate(
                document({"dose": field(value, "present", source)}), ["dose"], source
            )
            self.assertFalse(result["valid"])

    def test_measurements_detect_tenfold_and_unit_errors(self):
        self.assertEqual(measurements("five hundred milligrams"), measurements("0.5 g"))
        source = "I take 500 mg."
        for value in ("5000 mg", "500 mcg"):
            self.assertFalse(
                validate(
                    document({"dose": field(value, "present", source)}),
                    ["dose"],
                    source,
                )["valid"]
            )
        self.assertTrue(
            validate(
                document({"dose": field("0.5 g", "present", source)}), ["dose"], source
            )["valid"]
        )

    def test_wrong_evidence_role_is_rejected(self):
        source = "I don't have stones."
        obj = document({"cough": field(None, "absent", source)})
        self.assertFalse(validate(obj, ["cough"], source)["valid"])

    def test_explicit_uncertainty_must_survive(self):
        source = "I might have taken it last night."
        obj = {"time": field("last night", "present", "last night")}
        self.assertFalse(validate(document(obj), ["time"], source)["valid"])
        self.assertTrue(
            validate(document(obj, True, "might have"), ["time"], source)["valid"]
        )

    def test_missing_frequency_qualifier_is_rejected(self):
        source = "I take it once every morning."
        obj = document({"frequency": field("once", "present", source)})
        self.assertFalse(validate(obj, ["frequency"], source)["valid"])

    def test_confirmation_required_and_clarification_bounded(self):
        source = "I take 5 mg."
        obj = document({"dose": field("5 mg", "present", source)})
        valid = validate(obj, ["dose"], source)
        self.assertTrue(valid["valid"])
        self.assertFalse(valid["accepted_record"])
        self.assertTrue(
            validate(obj, ["dose"], source, confirmed=True)["accepted_record"]
        )
        missing = validate(
            document({"dose": field(None, "insufficient_detail", "")}),
            ["dose"],
            "Some tablets.",
        )
        self.assertEqual(clarification(missing, "en")["target_field"], "dose")
        self.assertIsNone(
            clarification(missing, "en", previous_clarifications=1)["text"]
        )

    def test_refusal_does_not_trigger_questions_or_become_no_medicine(self):
        source = "I prefer not to discuss my medicines."
        result = validate(
            document({"medicine": field(None, "declined", source)}),
            ["medicine"],
            source,
        )
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "declined")
        self.assertIsNone(clarification(result, "en")["text"])
        self.assertIn("declined", summary(result)["text"])

    def test_official_endpoints_and_no_credential_forwarding(self):
        self.assertEqual(
            endpoint_parts('"https://api.cognitive.microsofttranslator.com/"')[1],
            "/translate",
        )
        self.assertEqual(
            endpoint_parts("https://api-apc.cognitive.microsofttranslator.com")[1],
            "/translate",
        )
        self.assertEqual(
            endpoint_parts("https://fictional.cognitiveservices.azure.com")[1],
            "/translator/text/v3.0/translate",
        )
        for endpoint in (
            "http://api.cognitive.microsofttranslator.com",
            "https://example.com",
            "https://name:password@example.com",
        ):
            with self.assertRaises(ValueError):
                endpoint_parts(endpoint)


if __name__ == "__main__":
    unittest.main()
