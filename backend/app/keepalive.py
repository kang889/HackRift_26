"""Small keep-alive pool for stdlib http.client connections to one host.

Skips a TCP + TLS handshake per call. Each connection is lent to one thread at a
time; idle connections expire before typical server/proxy keep-alive limits.
"""

import http.client
import threading
import time

MAX_IDLE_CONNECTIONS = 4
IDLE_SECONDS = 50.0


class KeepAlivePool:
    def __init__(self, connect, *, max_idle=MAX_IDLE_CONNECTIONS, idle=IDLE_SECONDS):
        """Input: zero-arg connection factory | Action: store | Output: pool."""
        self._connect = connect
        self._max_idle, self._idle_seconds = max_idle, idle
        self._idle = []
        self._lock = threading.Lock()

    def request(self, method, path, body, headers, limit):
        """Input: request parts + body byte limit | Action: one pooled exchange |
        Output: (status, lowercase headers, body bytes).

        A reused socket the server closed while idle fails fast; that one case is
        retried immediately on a fresh connection. Timeouts are never resent.
        """
        connection, reused = self._checkout()
        try:
            return self._exchange(connection, method, path, body, headers, limit)
        except TimeoutError:
            raise
        except (OSError, http.client.HTTPException):
            if not reused:
                raise
        return self._exchange(self._connect(), method, path, body, headers, limit)

    def _exchange(self, connection, method, path, body, headers, limit):
        """Input: connection + request | Action: send, read | Output: response."""
        reusable = False
        try:
            connection.request(method, path, body, headers)
            response = connection.getresponse()
            data = response.read(limit)
            response_headers = {k.lower(): v for k, v in response.getheaders()}
            # Reuse only if the server keeps it open and the body was fully read.
            reusable = response.will_close is False and response.isclosed() is True
            return response.status, response_headers, data
        finally:
            if reusable:
                self._checkin(connection)
            else:
                connection.close()

    def close(self):
        """Input: none | Action: close every idle connection | Output: None."""
        with self._lock:
            idle, self._idle = self._idle, []
        for connection, _ in idle:
            connection.close()

    def _checkout(self):
        """Input: none | Action: reuse recent idle or open | Output: (conn, reused)."""
        now = time.monotonic()
        with self._lock:
            while self._idle:
                connection, idle_since = self._idle.pop()
                if now - idle_since < self._idle_seconds:
                    return connection, True
                connection.close()
        return self._connect(), False

    def _checkin(self, connection):
        """Input: healthy connection | Action: keep idle if room | Output: None."""
        with self._lock:
            if len(self._idle) < self._max_idle:
                self._idle.append((connection, time.monotonic()))
                return
        connection.close()
