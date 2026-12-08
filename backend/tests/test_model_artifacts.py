"""Artifact corruption and revision guards; these do not mock model inference."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from model_runtime.artifacts import check_prepared, verify_file

TEST_TEMP = Path(__file__).resolve().parents[2] / ".cache/r2-02/tests"


class ArtifactVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_TEMP.mkdir(parents=True, exist_ok=True)

    def test_same_size_corruption_is_rejected(self):
        original = b"GGUFverified-content"
        expected = {
            "size": len(original),
            "sha256": hashlib.sha256(original).hexdigest(),
        }
        with tempfile.TemporaryDirectory(dir=TEST_TEMP) as directory:
            path = Path(directory) / "model.gguf"
            path.write_bytes(original)
            verify_file(path, expected)
            path.write_bytes(b"GGUFcorrupt!-content")
            with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
                verify_file(path, expected)

    def test_non_gguf_payload_is_rejected_even_with_matching_hash(self):
        payload = b"HTML not model weights"
        expected = {
            "size": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
        with tempfile.TemporaryDirectory(dir=TEST_TEMP) as directory:
            path = Path(directory) / "model.gguf"
            path.write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "Not a GGUF"):
                verify_file(path, expected)

    def test_startup_refuses_different_volume_revision(self):
        with tempfile.TemporaryDirectory(dir=TEST_TEMP) as directory:
            (Path(directory) / "manifest.json").write_text(
                json.dumps({"pins": {"revision": "old"}}), encoding="utf-8"
            )
            with (
                patch(
                    "model_runtime.artifacts.load_pins",
                    return_value={"revision": "new"},
                ),
                self.assertRaisesRegex(ValueError, "Volume revisions differ"),
            ):
                check_prepared(directory)

    def test_missing_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=TEST_TEMP) as directory:
            with self.assertRaisesRegex(ValueError, "Missing or wrong-size"):
                verify_file(Path(directory) / "missing", {"size": 1})


if __name__ == "__main__":
    unittest.main()
