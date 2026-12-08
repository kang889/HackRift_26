import json
import unittest
from pathlib import Path
from string import Formatter

from app.survey import load_survey


class WordingCoverageTests(unittest.TestCase):
    def test_version_question_coverage_and_confirmation_slots(self):
        survey = load_survey()
        path = Path(__file__).resolve().parents[1] / "config/review/wording.json"
        catalog = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(catalog["survey_version"], survey.version)
        languages = {"en", "zh", "ms", "ta", "bn", "tl", "id"}
        self.assertEqual(set(catalog["language_review"]), languages)
        prompts = catalog["prompts"]
        for question in survey.questions:
            for variant in ("patient", "helper", "clarify"):
                self.assertIn(f"{question.id}.{variant}", prompts)
        for key in survey.messages:
            self.assertIn(f"message.{key}", prompts)
        for key, localized in prompts.items():
            self.assertEqual(set(localized), languages, key)
            for language, value in localized.items():
                with self.subTest(key=key, language=language):
                    self.assertTrue(value.strip())
                    slots = [
                        name
                        for _, name, _, _ in Formatter().parse(value)
                        if name is not None
                    ]
                    self.assertEqual(
                        slots, ["answer"] if key == "message.confirm" else []
                    )
