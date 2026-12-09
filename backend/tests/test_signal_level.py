"""signal_level: the vectorised path must match the pure-Python path exactly."""

import importlib.util
import math
import random
import struct
import unittest
from unittest.mock import patch

from app.audio import (
    SAMPLE_RATE,
    AudioError,
    AudioLimits,
    _levels_numpy,
    _levels_python,
    signal_level,
)

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
FRAME = SAMPLE_RATE // 50
THRESHOLD = 32768**2 * 10 ** (AudioLimits().active_frame_dbfs / 10)


def pcm(samples):
    return struct.pack(f"<{len(samples)}h", *samples)


def cases():
    rng = random.Random(7)
    tone = [
        round(4096 * math.sin(math.tau * 220 * i / SAMPLE_RATE)) for i in range(16000)
    ]
    bursts = [
        rng.randint(-32768, 32767) if (i // 900) % 3 == 0 else 0 for i in range(20_013)
    ]
    quiet = [rng.randint(-40, 40) for _ in range(8_000)]
    return {"tone": pcm(tone), "bursts_partial_frame": pcm(bursts), "quiet": pcm(quiet)}


class SignalLevelTests(unittest.TestCase):
    @unittest.skipUnless(HAS_NUMPY, "numpy is only in the AI service images")
    def test_numpy_and_python_paths_agree_exactly(self):
        import numpy as np

        for name, data in cases().items():
            with self.subTest(name=name):
                self.assertEqual(
                    _levels_numpy(np, data, FRAME, THRESHOLD),
                    _levels_python(data, FRAME, THRESHOLD),
                )

    def test_python_fallback_when_numpy_is_absent(self):
        data = cases()["tone"]
        with patch.dict("sys.modules", {"numpy": None}):
            level = signal_level(data, AudioLimits())
            with self.assertRaises(AudioError):
                signal_level(cases()["quiet"], AudioLimits())
            with self.assertRaises(AudioError):
                signal_level(b"", AudioLimits())
        self.assertAlmostEqual(level, -21.07, places=1)
