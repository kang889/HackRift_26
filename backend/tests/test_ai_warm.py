"""R1's GPU warm-up throttle and answer-timing pass-through (no network)."""

import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from app import ai
from app.service.client import AiServiceError


class WarmTests(unittest.TestCase):
    def inference(self, clock):
        client = Mock()
        pinged = threading.Event()
        client.readiness.side_effect = lambda **_: pinged.set()
        return ai.Inference(client, clock=clock), client, pinged

    def test_pings_once_per_interval(self):
        now = [100.0]
        inference, client, pinged = self.inference(lambda: now[0])
        self.assertTrue(inference.warm_soon())
        self.assertTrue(pinged.wait(2))
        self.assertFalse(inference.warm_soon())  # Within WARM_INTERVAL.
        now[0] += ai.WARM_INTERVAL
        for _ in range(200):  # Wait for the first ping thread to finish.
            if inference.warm_soon():
                break
            threading.Event().wait(0.01)
        else:
            self.fail("second ping never started")
        client.readiness.assert_called_with(gpu=True, language_id=False)

    def test_language_id_warm_is_not_skipped_by_a_recent_gpu_ping(self):
        now = [0.0]
        inference, client, pinged = self.inference(lambda: now[0])
        self.assertTrue(inference.warm_soon())
        self.assertTrue(pinged.wait(2))
        pinged.clear()
        for _ in range(200):  # GPU-only ping just ran; a LID preload still runs.
            if inference.warm_soon(language_id=True):
                break
            threading.Event().wait(0.01)
        else:
            self.fail("language-ID warm-up was throttled by a GPU-only ping")
        self.assertTrue(pinged.wait(2))
        client.readiness.assert_called_with(gpu=True, language_id=True)
        self.assertFalse(inference.warm_soon())  # It also counted as a GPU ping.

    def test_never_two_pings_in_flight(self):
        release = threading.Event()
        client = Mock()
        client.readiness.side_effect = lambda **_: release.wait(2)
        now = [0.0]
        inference = ai.Inference(client, clock=lambda: now[0])
        self.assertTrue(inference.warm_soon())
        now[0] += ai.WARM_INTERVAL * 2
        self.assertFalse(inference.warm_soon())  # First still running.
        release.set()

    def test_warm_failure_is_swallowed(self):
        client = Mock()
        client.readiness.side_effect = AiServiceError(503, "x", "gpu", True, "r")
        ai.Inference(client).warm()  # Must not raise.


class LatencyTests(unittest.TestCase):
    def test_remote_stage_latencies_reach_the_result(self):
        client = Mock()
        client.infer_answer.return_value = {
            "status": "ok",
            "session_id": "s1",
            "question_id": "q1",
            "native_transcript": "x",
            "english_translation": "x",
            "interpretation": None,
            "latencies": {"whisper": 0.5, "qwen": 1.2, "total": 2.0},
        }
        session = SimpleNamespace(
            session_id="s1", language="en", revision=1, source="manual"
        )
        context = SimpleNamespace(question_id="q1", text="?", fields=[])
        result = ai.Inference(client).process(
            ai.RemoteAudio(b"RIFF", "audio/wav"), session, context
        )
        self.assertEqual(result.latencies["qwen"], 1.2)
