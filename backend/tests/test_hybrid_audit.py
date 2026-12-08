"""Protect the offline audit denominator and binding to actual model outputs."""

import copy
import json
import unittest
from pathlib import Path

from benchmarks.r2_03c.evaluate import calculate


class HybridAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        package = Path(__file__).resolve().parents[1] / "benchmarks/r2_03c"
        cls.root = package / "evidence"
        cls.review = json.loads((package / "review.json").read_text(encoding="utf-8"))

    def test_rejected_answers_stay_in_accuracy_denominator(self):
        scores = calculate(self.root, self.review)
        evaluation = scores["cohorts"]["evaluation"]["all"]
        self.assertEqual(evaluation["n"], 49)
        self.assertLess(evaluation["guard_valid"], evaluation["n"])
        self.assertEqual(evaluation["pipeline_correct"], 13)
        self.assertEqual(evaluation["accepted_records"], 0)
        incomplete = copy.deepcopy(self.review)
        del incomplete["cohorts"]["evaluation"]["c_en_declined"]
        with self.assertRaisesRegex(ValueError, "Every requested clip"):
            calculate(self.root, incomplete)

    def test_changed_outputs_cannot_reuse_old_semantic_review(self):
        changed = copy.deepcopy(self.review)
        changed["raw_results_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Changed actual outputs"):
            calculate(self.root, changed)
