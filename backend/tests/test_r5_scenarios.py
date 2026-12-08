import json
import unittest
import wave
from array import array
from pathlib import Path

from app.survey import load_survey


class ScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1] / "integration/r5"
        cls.manifest = json.loads((cls.root / "scenarios.json").read_text("utf-8"))

    def test_fields_and_clarification_match_live_survey(self):
        survey = load_survey()
        self.assertEqual(self.manifest["survey_version"], survey.version)
        questions = {question.id: question for question in survey.questions}
        cases = self.manifest["cases"]
        self.assertEqual(len({c["id"] for c in cases}), len(cases))
        self.assertEqual(
            {c["language"] for c in cases}, {"en", "zh", "ms", "ta", "bn", "tl", "id"}
        )
        self.assertTrue(
            {
                "clear",
                "vague",
                "negated",
                "contradictory",
                "unknown",
                "declined",
                "off_topic",
                "correction",
            }
            <= {c["category"] for c in cases}
        )
        for case in cases:
            with self.subTest(case=case["id"]):
                question = questions[case["question_id"]]
                expected = case["expected"]
                fields = expected["fields"]
                self.assertTrue(fields.keys() <= {f.name for f in question.fields})
                self.assertEqual(
                    bool(question.missing(fields)),
                    expected["next_step"] == "clarify_once",
                )
                for item in fields.values():
                    self.assertEqual(
                        item["value"] is not None, item["assertion"] == "present"
                    )
                self.assertTrue(case["english_meaning"] and expected["handover"])

    def test_reporter_survives_helper_entry_and_disagreement(self):
        accounts = [
            c
            for c in self.manifest["cases"]
            if c["expected"].get("scenario") == "disputed_medicine"
        ]
        self.assertEqual(len(accounts), 2)
        patient, helper = accounts
        self.assertEqual(patient["contributor"]["entered_by"], "helper")
        self.assertEqual(patient["contributor"]["source"], "patient")
        self.assertEqual(helper["contributor"]["source"], "helper")
        self.assertEqual(helper["expected"]["next_step"], "retain_separate_account")
        self.assertEqual(
            patient["expected"]["fields"]["medication_name"]["assertion"], "absent"
        )
        self.assertEqual(
            helper["expected"]["fields"]["medication_name"]["assertion"], "unknown"
        )

    def test_recordings_have_supported_format_and_signal(self):
        for case in self.manifest["cases"]:
            with self.subTest(case=case["id"]):
                with wave.open(str(self.root / case["audio"]), "rb") as audio:
                    self.assertEqual(
                        (
                            audio.getnchannels(),
                            audio.getsampwidth(),
                            audio.getframerate(),
                        ),
                        (1, 2, 16000),
                    )
                    frames = audio.getnframes()
                    self.assertTrue(4000 <= frames <= 320000)
                    samples = array("h", audio.readframes(frames))
                    self.assertEqual(len(samples), frames)
                    self.assertGreater(max(samples) - min(samples), 200)
