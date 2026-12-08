"""Guard evaluation integrity, reference leakage and misleading parser success."""

import unittest
from unittest.mock import MagicMock

from benchmarks.r2_03.corpus import build_corpus
from benchmarks.r2_03.engine import model_case
from benchmarks.r2_03.evaluate import calculate
from benchmarks.r2_03.metrics import error_rates, extraction_diagnostics


class BenchmarkIntegrityTests(unittest.TestCase):
    def test_changed_outputs_require_a_new_review(self):
        root = MagicMock()
        root.__truediv__.return_value.read_bytes.return_value = b"changed outputs"
        with self.assertRaisesRegex(ValueError, "new textual audit"):
            calculate(root, {"raw_results_sha256": "previously-reviewed-hash"})

    def test_gold_text_and_expected_values_are_never_sent_to_model(self):
        case = build_corpus()["cases"][0]
        metadata = model_case(case)
        for forbidden in (
            "utterance",
            "expected_facts",
            "expected_status",
            "expected_answer_en",
            "critical_checks",
        ):
            self.assertNotIn(forbidden, metadata)

    def test_corpus_has_six_unique_scenarios_for_each_language(self):
        cases = build_corpus()["cases"]
        self.assertEqual(len(cases), len({case["id"] for case in cases}))
        for language in ("en", "zh", "ms", "ta"):
            subset = [case for case in cases if case["language"] == language]
            self.assertEqual(len(subset), 6)
            self.assertEqual(len({case["utterance"] for case in subset}), 6)

    def test_fenced_json_is_diagnostic_recovery_not_raw_success(self):
        text = (
            '```json\n{"answer_en":"none","status":"ok",'
            '"value":{"x":"none"},"follow_up_text":null}\n```'
        )
        score = extraction_diagnostics(text, ["x"])
        self.assertTrue(score["fence_recovered"])
        self.assertFalse(score["raw_json_valid"])
        self.assertFalse(score["raw_schema_valid"])

    def test_duplicate_keys_are_rejected(self):
        self.assertIsNone(
            extraction_diagnostics('{"status":"ok","status":"vague"}', ["x"])["object"]
        )

    def test_cer_measures_mandarin_without_word_spaces(self):
        score = error_rates("左膝疼。", "<Speaker1>: 右膝疼")
        self.assertEqual(score["character_errors"], 1)
        self.assertEqual(score["reference_characters"], 3)


if __name__ == "__main__":
    unittest.main()
