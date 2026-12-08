"""Prevent reference leakage, false evidence acceptance and unknown/none collapse."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from benchmarks.r2_03.corpus import build_corpus
from benchmarks.r2_03b.corpus import extra_cases, inference_cases
from benchmarks.r2_03b.evaluate_modular import calculate
from benchmarks.r2_03b.modular import ResidentSession
from benchmarks.r2_03b.prompts import extract, translate
from benchmarks.r2_03b.validation import validate


class ModularBenchmarkTests(unittest.TestCase):
    def test_changed_outputs_cannot_reuse_the_semantic_audit(self):
        with patch("pathlib.Path.read_bytes", return_value=b"changed outputs"):
            with self.assertRaisesRegex(ValueError, "new textual audit"):
                calculate("unused", {"raw_results_sha256": "old-hash"})

    def test_resource_snapshot_is_independent_of_later_monitor_updates(self):
        session = ResidentSession()
        session.monitor = SimpleNamespace(
            peak_rss_mib=123,
            peak_vram_mib=456,
            samples=1,
            phases={"inference": {"peak_device_vram_mib": 456}},
        )
        snapshot = session.resource_snapshot()
        session.monitor.phases["inference"]["peak_device_vram_mib"] = 999
        self.assertEqual(snapshot["phases"]["inference"]["peak_device_vram_mib"], 456)
        self.assertEqual(snapshot["container_identity"], session.identity)

    def test_extraction_prompt_does_not_include_reference_facts(self):
        case = build_corpus()["cases"][0]
        prompt = extract("A separate fictional input", case)
        self.assertNotIn(case["utterance"], prompt)
        self.assertNotIn(case["expected_answer_en"], prompt)
        self.assertNotIn("left knee", prompt)
        self.assertNotIn("left knee", translate("A separate input", "zh"))

    def test_only_language_and_id_in_speech_metadata(self):
        self.assertEqual(set(inference_cases(extra_cases())[0]), {"id", "language"})
        cases = extra_cases()
        self.assertEqual(len(cases), 18)
        self.assertEqual(len({case["utterance"] for case in cases}), 18)

    def test_invented_evidence_is_rejected(self):
        output = {
            "location": {
                "state": "reported",
                "value": "right hand",
                "evidence": "right hand hurts",
            }
        }
        result = validate(json.dumps(output), ["location"], "My left knee hurts.")
        self.assertFalse(result["accepted"])

    def test_unknown_and_negative_remain_distinct(self):
        for state, value, text in (
            ("unknown", "unknown", "I do not know the medicine name."),
            ("negative", "none", "I take no medicines."),
        ):
            obj = {"medicine": {"state": state, "value": value, "evidence": text}}
            result = validate(json.dumps(obj), ["medicine"], text)
            self.assertTrue(result["accepted"])
            self.assertEqual(result["status"], "ok")
        obj = {
            "medicine": {
                "state": "unknown",
                "value": "unknown",
                "evidence": "No medicines.",
            }
        }
        self.assertFalse(
            validate(json.dumps(obj), ["medicine"], "No medicines.")["accepted"]
        )

    def test_unprovided_dose_and_generic_name_require_clarification(self):
        obj = {
            "medicine": {
                "state": "reported",
                "value": "tablets",
                "evidence": "Some tablets daily.",
            },
            "dose": {"state": "missing", "value": None, "evidence": ""},
        }
        result = validate(json.dumps(obj), ["medicine", "dose"], "Some tablets daily.")
        self.assertTrue(result["accepted"])
        self.assertEqual(result["status"], "vague")
        self.assertEqual(set(result["missing_fields"]), {"medicine", "dose"})

    def test_duplicate_fields_are_not_silently_accepted(self):
        self.assertFalse(
            validate('{"dose":null,"dose":null}', ["dose"], "")["accepted"]
        )


if __name__ == "__main__":
    unittest.main()
