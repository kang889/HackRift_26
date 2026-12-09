"""Reusable stdlib-only client for the internal AI service (for R1's backend).

Configuration: AI_SERVICE_URL and AI_SERVICE_TOKEN (server-side only; never in
browser code or logs). Uses http.client, so redirects are never followed and the
bearer token cannot be forwarded to another origin.

Every endpoint is side-effect free (no persistence), so bounded retries of
429/502/503 are safe. 504 is not retried by default to avoid doubling long waits.
"""

import base64
import http.client
import json
import os
import threading
import time
import uuid
from urllib.parse import urlencode, urlsplit

DEFAULT_URL = "https://kang889--voice-ai-service.us-east.modal.run"
RETRY_STATUSES = frozenset({429, 502, 503})
MAX_IDLE_CONNECTIONS = 4
# Below typical proxy keep-alive limits, so a pooled socket is rarely stale.
IDLE_SECONDS = 50.0


class AiServiceError(Exception):
    """Input: HTTP failure | Action: expose safe fields | Output: exception.

    `body` keeps the parsed JSON so callers can read preserved partial stages
    (e.g. native_transcript) from a failed combined inference.
    """

    def __init__(self, status, code, component, retryable, request_id, body=None):
        super().__init__(f"{status} {component}:{code}")
        self.status, self.code, self.component = status, code, component
        self.retryable, self.request_id, self.body = retryable, request_id, body
        self.fallback = (body or {}).get("fallback")


class AiServiceClient:
    def __init__(
        self,
        base_url=None,
        token=None,
        *,
        timeout=150.0,
        retries=1,
        backoff=1.0,
        connection_factory=None,
    ):
        base_url = base_url or os.environ.get("AI_SERVICE_URL", DEFAULT_URL)
        token = token if token is not None else os.environ.get("AI_SERVICE_TOKEN", "")
        url = urlsplit(base_url)
        local = url.hostname in {"127.0.0.1", "localhost"}
        if url.scheme not in {"https", "http"} or (url.scheme == "http" and not local):
            raise ValueError("HTTPS AI service URL required (HTTP only for localhost)")
        if url.username or url.password or url.query or url.fragment:
            raise ValueError("AI service URL must not embed credentials or query")
        if not token or not token.strip():
            raise ValueError("AI_SERVICE_TOKEN required")
        self.scheme, self.host, self.port = url.scheme, url.hostname, url.port
        self.prefix = url.path.rstrip("/")
        self._token = token.strip()
        self.timeout, self.retries, self.backoff = timeout, retries, backoff
        self._factory = connection_factory
        # Keep-alive pool: skips a TCP+TLS handshake per call. Each connection
        # is used by one thread at a time (checked out under the lock).
        self._idle = []
        self._idle_lock = threading.Lock()

    def __repr__(self):
        return f"AiServiceClient({self.scheme}://{self.host})"  # Never the token.

    # ---------------- capabilities ----------------

    def health(self):
        return self._json("GET", "/v1/health")

    def readiness(self, *, gpu=False, language_id=False):
        query = urlencode(
            {"gpu": str(gpu).lower(), "language_id": str(language_id).lower()}
        )
        return self._json("GET", "/v1/ready?" + query)

    def preprocess(self, audio, content_type=None, **kw):
        return self._json(
            "POST", "/v1/audio/preprocess", _audio(audio, content_type), **kw
        )

    def detect_language(self, audio, content_type=None, **kw):
        return self._json(
            "POST", "/v1/audio/detect-language", _audio(audio, content_type), **kw
        )

    def transcribe(self, audio, content_type, session, **kw):
        payload = {**_audio(audio, content_type), "session": session}
        return self._json("POST", "/v1/transcribe", payload, **kw)

    def translate(self, text, source_language, target_language, **kw):
        payload = {
            "text": text,
            "source_language": source_language,
            "target_language": target_language,
        }
        return self._json("POST", "/v1/translate", payload, **kw)

    def interpret(self, english_text, question, **kw):
        payload = {"english_text": english_text, "question": question}
        return self._json("POST", "/v1/interpret", payload, **kw)

    def infer_answer(self, audio, content_type, session, question, **kw):
        payload = {
            **_audio(audio, content_type),
            "session": session,
            "question": question,
        }
        return self._json("POST", "/v1/answers/infer", payload, **kw)

    def synthesize(self, text, language, kind="questionnaire", prompt_id=None, **kw):
        """Output: (mp3_bytes, metadata). On AiServiceError with fallback
        'display_text', keep showing the text; do not fabricate audio."""
        payload = {"text": text, "language": language, "kind": kind}
        if prompt_id is not None:
            payload["prompt_id"] = prompt_id
        status, headers, data = self._send("POST", "/v1/tts", payload, **kw)
        meta = {
            key[6:].lower(): value
            for key, value in headers.items()
            if key.lower().startswith("x-tts-")
        }
        meta["content_type"] = headers.get("content-type", "")
        meta["request_id"] = headers.get("x-request-id")
        return data, meta

    # ---------------- transport ----------------

    def _json(self, method, path, payload=None, **kw):
        _, _, data = self._send(method, path, payload, **kw)
        return json.loads(data)

    def _send(self, method, path, payload=None, *, request_id=None, retries=None):
        """Input: request | Action: bounded HTTPS with retries | Output: response."""
        request_id = request_id or uuid.uuid4().hex  # Same ID across retries.
        body = None
        headers = {
            "Authorization": "Bearer " + self._token,
            "X-Request-ID": request_id,
            "Accept": "application/json, audio/mpeg",
        }
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        attempts = 1 + (self.retries if retries is None else retries)
        for attempt in range(attempts):
            last = attempt == attempts - 1
            try:
                status, response_headers, data = self._once(method, path, body, headers)
            except (OSError, http.client.HTTPException):
                if last:
                    raise AiServiceError(
                        None, "transport_failed", "client", True, request_id
                    ) from None
                time.sleep(self.backoff * (attempt + 1))
                continue
            if 200 <= status < 300:
                return status, response_headers, data
            if status in RETRY_STATUSES and not last:
                time.sleep(self.backoff * (attempt + 1))
                continue
            raise _error(status, data, request_id)
        raise AssertionError("unreachable")

    def _once(self, method, path, body, headers):
        """Input: request | Action: one pooled exchange | Output: response.

        A reused keep-alive socket may have been closed by the server while idle;
        that failure is retried once immediately on a fresh connection.
        """
        connection, reused = self._checkout()
        try:
            return self._exchange(connection, method, path, body, headers)
        except TimeoutError:
            raise  # A real timeout: never double the wait.
        except (OSError, http.client.HTTPException):
            if not reused:
                raise
        return self._exchange(self._connect(), method, path, body, headers)

    def _exchange(self, connection, method, path, body, headers):
        """Input: connection + request | Action: send, read fully | Output: response."""
        reusable = False
        try:
            connection.request(method, self.prefix + path, body, headers)
            response = connection.getresponse()
            data = response.read(8 * 1024 * 1024)
            response_headers = {k.lower(): v for k, v in response.getheaders()}
            # Reuse only if the server keeps it open and the body was fully read.
            reusable = response.will_close is False and response.isclosed() is True
            return response.status, response_headers, data
        finally:
            if reusable:
                self._checkin(connection)
            else:
                connection.close()

    def _connect(self):
        """Input: none | Action: open a new connection | Output: connection."""
        if self._factory is not None:
            return self._factory(self.host, self.port, self.timeout)
        if self.scheme == "https":
            return http.client.HTTPSConnection(
                self.host, self.port, timeout=self.timeout
            )
        return http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)

    def _checkout(self):
        """Input: none | Action: reuse recent idle or open | Output: (conn, reused)."""
        now = time.monotonic()
        with self._idle_lock:
            while self._idle:
                connection, idle_since = self._idle.pop()
                if now - idle_since < IDLE_SECONDS:
                    return connection, True
                connection.close()
        return self._connect(), False

    def _checkin(self, connection):
        """Input: healthy connection | Action: keep it idle if room | Output: None."""
        with self._idle_lock:
            if len(self._idle) < MAX_IDLE_CONNECTIONS:
                self._idle.append((connection, time.monotonic()))
                return
        connection.close()


def _audio(audio, content_type):
    if not isinstance(audio, (bytes, bytearray)):
        raise TypeError("audio must be bytes")
    return {
        "audio_base64": base64.b64encode(bytes(audio)).decode("ascii"),
        "content_type": content_type,
    }


def _error(status, data, request_id):
    try:
        body = json.loads(data)
        detail = body.get("error") or {}
    except (ValueError, AttributeError):
        body, detail = None, {}
    return AiServiceError(
        status,
        detail.get("code", "http_" + str(status)),
        detail.get("component", "service"),
        bool(detail.get("retryable", status in RETRY_STATUSES)),
        (body or {}).get("request_id", request_id),
        body,
    )
