"""R2-07 example client: auth header, retries, errors, TTS; no network."""

import http.client
import json
import unittest
from unittest.mock import Mock, patch

from app.service.client import AiServiceClient, AiServiceError

TOKEN = "fictional-client-token"


def reply(status, body=b"", headers=()):
    response = Mock(status=status)
    response.read.return_value = (
        body if isinstance(body, bytes) else json.dumps(body).encode()
    )
    response.getheaders.return_value = list(headers)
    return response


def factory(*responses):
    connections = []

    def make(host, port, timeout):
        connection = Mock()
        connection.getresponse.return_value = responses[len(connections)]
        connections.append(connection)
        return connection

    return make, connections


class ClientTests(unittest.TestCase):
    def client(self, make, **kw):
        return AiServiceClient(
            "https://kang889--voice-ai-service.modal.run",
            TOKEN,
            connection_factory=make,
            backoff=0,
            **kw,
        )

    def test_sends_bearer_request_id_and_json(self):
        make, connections = factory(reply(200, {"status": "ok", "text": "No fever."}))
        result = self.client(make).translate(
            "没有发烧。", "zh", "en", request_id="r1-1"
        )
        self.assertEqual(result["text"], "No fever.")
        method, path, body, headers = connections[0].request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/translate"))
        self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
        self.assertEqual(headers["X-Request-ID"], "r1-1")
        self.assertEqual(json.loads(body)["source_language"], "zh")
        connections[0].close.assert_called_once()

    def test_retries_503_once_with_same_request_id(self):
        make, connections = factory(
            reply(
                503,
                {
                    "status": "error",
                    "error": {"code": "x", "component": "gpu", "retryable": True},
                },
            ),
            reply(200, {"status": "ok"}),
        )
        self.client(make).readiness(gpu=True)
        self.assertEqual(len(connections), 2)
        ids = {c.request.call_args.args[3]["X-Request-ID"] for c in connections}
        self.assertEqual(len(ids), 1)
        self.assertIn("gpu=true", connections[0].request.call_args.args[1])

    def test_no_retry_for_client_errors_or_timeouts(self):
        for status in (422, 504):
            body = {
                "status": "error",
                "request_id": "srv-1",
                "error": {
                    "component": "request",
                    "code": "invalid_request",
                    "retryable": False,
                },
            }
            make, connections = factory(reply(status, body), reply(200, {}))
            with self.assertRaises(AiServiceError) as caught:
                self.client(make).interpret("x", {"question_id": "q"})
            self.assertEqual(len(connections), 1)
            self.assertEqual(
                (caught.exception.status, caught.exception.code),
                (status, "invalid_request"),
            )
            self.assertEqual(caught.exception.request_id, "srv-1")

    def test_failed_inference_exposes_preserved_partial_stages(self):
        body = {
            "status": "error",
            "native_transcript": "我对青霉素过敏",
            "errors": [
                {
                    "component": "translator",
                    "code": "translator_timeout",
                    "retryable": True,
                }
            ],
        }
        make, _ = factory(reply(504, body))
        with self.assertRaises(AiServiceError) as caught:
            self.client(make).infer_answer(b"RIFF", "audio/wav", {}, {})
        self.assertEqual(caught.exception.body["native_transcript"], "我对青霉素过敏")

    def test_tts_returns_audio_bytes_and_metadata(self):
        make, _ = factory(
            reply(
                200,
                b"\xff\xf3mp3",
                [
                    ("Content-Type", "audio/mpeg"),
                    ("X-TTS-Voice", "zh-CN-XiaoxiaoNeural"),
                    ("X-TTS-Cached", "true"),
                ],
            )
        )
        audio, meta = self.client(make).synthesize("您好", "zh", prompt_id="greeting")
        self.assertEqual(audio, b"\xff\xf3mp3")
        self.assertEqual(
            (meta["voice"], meta["cached"], meta["content_type"]),
            ("zh-CN-XiaoxiaoNeural", "true", "audio/mpeg"),
        )

    def test_tts_failure_carries_display_text_fallback(self):
        body = {
            "status": "error",
            "error": {"component": "tts", "code": "tts_timeout", "retryable": True},
            "fallback": "display_text",
        }
        make, _ = factory(reply(504, body))
        with self.assertRaises(AiServiceError) as caught:
            self.client(make).synthesize("您好", "zh")
        self.assertEqual(caught.exception.fallback, "display_text")

    def test_transport_error_retried_then_reported(self):
        def broken(host, port, timeout):
            connection = Mock()
            connection.request.side_effect = OSError("network down")
            return connection

        with self.assertRaises(AiServiceError) as caught:
            self.client(broken).health()
        self.assertEqual(caught.exception.code, "transport_failed")

    def test_configuration_guards_and_token_never_in_repr(self):
        with self.assertRaises(ValueError):
            AiServiceClient("http://example.com", TOKEN)
        with self.assertRaises(ValueError):
            AiServiceClient("https://user:pw@example.com", TOKEN)
        with patch.dict("os.environ", {}, clear=True), self.assertRaises(ValueError):
            AiServiceClient("https://example.com")
        client = AiServiceClient("http://127.0.0.1:8000", TOKEN)
        self.assertNotIn(TOKEN, repr(client))


def keepalive(status, body):
    response = reply(status, body)
    response.will_close = False
    response.isclosed.return_value = True  # Body fully read.
    return response


class ConnectionReuseTests(unittest.TestCase):
    def client(self, make):
        return AiServiceClient(
            "https://kang889--voice-ai-service.modal.run",
            TOKEN,
            connection_factory=make,
            backoff=0,
        )

    def test_keep_alive_connection_is_reused(self):
        connection = Mock()
        connection.getresponse.side_effect = [
            keepalive(200, {"status": "ok"}),
            keepalive(200, {"status": "ok"}),
        ]
        make = Mock(return_value=connection)
        client = self.client(make)
        client.health()
        client.health()
        make.assert_called_once()
        connection.close.assert_not_called()

    def test_stale_pooled_connection_retries_once_on_fresh_one(self):
        stale, fresh = Mock(), Mock()
        stale.getresponse.side_effect = [
            keepalive(200, {"status": "ok"}),
            http.client.RemoteDisconnected("closed while idle"),
        ]
        fresh.getresponse.return_value = reply(200, {"status": "ok"})
        make = Mock(side_effect=[stale, fresh])
        client = self.client(make)
        client.health()
        self.assertEqual(client.health(), {"status": "ok"})
        self.assertEqual(make.call_count, 2)
        stale.close.assert_called_once()

    def test_timeout_on_pooled_connection_is_not_resent_immediately(self):
        pooled = Mock()
        pooled.getresponse.side_effect = [
            keepalive(200, {"status": "ok"}),
            TimeoutError(),
        ]
        make = Mock(return_value=pooled)
        client = AiServiceClient(
            "https://kang889--voice-ai-service.modal.run",
            TOKEN,
            connection_factory=make,
            retries=0,
        )
        client.health()
        with self.assertRaises(AiServiceError) as caught:
            client.health()
        self.assertEqual(caught.exception.code, "transport_failed")
        make.assert_called_once()

    def test_server_closing_or_partial_body_is_never_pooled(self):
        closing = reply(200, {"status": "ok"})
        closing.will_close = True
        partial = keepalive(200, {"status": "ok"})
        partial.isclosed.return_value = False
        for response in (closing, partial):
            connection = Mock()
            connection.getresponse.return_value = response
            self.client(Mock(return_value=connection)).health()
            connection.close.assert_called_once()

    def test_idle_connections_expire(self):
        connection = Mock()
        connection.getresponse.return_value = keepalive(200, {"status": "ok"})
        make = Mock(return_value=connection)
        client = self.client(make)
        with patch("app.service.client.time.monotonic", side_effect=[0.0, 0.0]):
            client.health()
        with patch("app.service.client.time.monotonic", return_value=1000.0):
            client.health()
        self.assertEqual(make.call_count, 2)
