"""Reusable Azure Speech TTS adapter for mascot spoken prompts; CPU-only, no GPU.

Reuses the existing `azure-speech` Modal secret (`SPEECH_KEY`, `SPEECH_REGION`)
and the REST synthesis pattern already verified in R2-01/R2-03. Translation and
speech synthesis stay separate: this adapter accepts native-language text and
returns browser-playable audio with content-type metadata. It never translates,
confirms, saves or advances the questionnaire.
"""

import hashlib
import http.client
import os
import re
import time
from dataclasses import dataclass, field
from threading import Lock
from xml.sax.saxutils import escape

from app.inference.types import InferenceFailure
from app.keepalive import KeepAlivePool

# Explicit confirmed-language -> Azure neural voice mapping. en/zh/ms/ta voices
# were actually verified in the R2-01 smoke; bn/tl/id use documented GA neural
# voices that each deployment must confirm through the regional voice list.
VOICES = {
    "en": ("en-SG-LunaNeural", "en-SG"),
    "zh": ("zh-CN-XiaoxiaoNeural", "zh-CN"),
    "ms": ("ms-MY-YasminNeural", "ms-MY"),
    "ta": ("ta-SG-VenbaNeural", "ta-SG"),
    "bn": ("bn-IN-TanishaaNeural", "bn-IN"),
    "tl": ("fil-PH-BlessicaNeural", "fil-PH"),
    "id": ("id-ID-GadisNeural", "id-ID"),
}

# Message categories this adapter speaks. Questionnaire prompts are static and
# cacheable; confirmation and clarification are patient-specific and never cached.
MESSAGE_KINDS = ("questionnaire", "confirmation", "clarification")
CACHEABLE_KINDS = ("questionnaire",)

# Browser-compatible MP3 output; Content-Type returned alongside the audio bytes.
OUTPUT_FORMAT = "audio-24khz-48kbitrate-mono-mp3"
CONTENT_TYPE = "audio/mpeg"

MAX_TEXT_LENGTH = 1000


@dataclass(frozen=True)
class SpeechAudio:
    """Synthesized audio plus metadata for a browser Audio element."""

    audio: bytes = field(repr=False)
    content_type: str
    voice: str
    locale: str
    language: str
    kind: str
    seconds: float
    cached: bool = False


def _clean(value):
    value = value.strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1].strip()
    return value


class AzureSpeechClient:
    """Minimal Azure Speech REST client. Loads credentials lazily; never logs them.

    Input: SPEECH_KEY/SPEECH_REGION from environment (the `azure-speech` secret).
    Action: exchange a short-lived token, then POST SSML for synthesis.
    Output: raw audio bytes for the configured MP3 format.
    """

    def __init__(self, *, timeout=12, token_ttl=540):
        if timeout <= 0:
            raise ValueError("Positive Speech timeout required")
        self.timeout = timeout
        self.token_ttl = token_ttl
        self._key = None
        self._region = None
        self._tts_host = None
        self._token_host = None
        self._token = None
        self._token_expiry = 0.0
        self._lock = Lock()
        # One keep-alive pool per Azure host (token and synthesis endpoints).
        self._pools = {}
        self._lock_pools = Lock()

    def _load_config(self):
        # Input: environment secret | Action: validate | Output: host endpoints.
        if self._key is not None:
            return
        key = _clean(os.environ.get("SPEECH_KEY", ""))
        region = _clean(os.environ.get("SPEECH_REGION", ""))
        if not key or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", region):
            raise InferenceFailure("tts", "tts_configuration_error")
        self._key = key
        self._region = region
        self._tts_host = f"{region}.tts.speech.microsoft.com"
        self._token_host = f"{region}.api.cognitive.microsoft.com"

    def _request(
        self, host, method, path, headers, body=None, *, limit=4 * 1024 * 1024
    ):
        """Input: HTTPS request parts | Action: bounded call on a kept-alive
        connection to that Azure host | Output: (status, data)."""
        with self._lock_pools:
            pool = self._pools.get(host)
            if pool is None:
                pool = self._pools[host] = KeepAlivePool(
                    lambda: http.client.HTTPSConnection(host, timeout=self.timeout)
                )
        status, _, data = pool.request(method, path, body, headers, limit + 1)
        return status, data

    def _get_token(self):
        # Input: cached token | Action: refresh if expired | Output: bearer token.
        now = time.monotonic()
        if self._token is not None and now < self._token_expiry:
            return self._token
        try:
            status, body = self._request(
                self._token_host,
                "POST",
                "/sts/v1.0/issueToken",
                {"Ocp-Apim-Subscription-Key": self._key},
                b"",
            )
        except TimeoutError:
            raise InferenceFailure("tts", "tts_timeout") from None
        except (OSError, http.client.HTTPException):
            raise InferenceFailure("tts", "tts_request_failed") from None
        if status != 200 or not body:
            # 401/403 indicate authentication failure; body is never exposed.
            raise InferenceFailure("tts", "tts_authentication_failed")
        self._token = body.decode("utf-8").strip()
        self._token_expiry = now + self.token_ttl
        return self._token

    def synthesize(self, text, voice, locale):
        # Input: text/voice/locale | Action: token + SSML POST | Output: audio bytes.
        self._load_config()
        with self._lock:
            token = self._get_token()
        ssml = (
            '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            f'xml:lang="{escape(locale)}"><voice name="{escape(voice)}">'
            f"{escape(text)}</voice></speak>"
        )
        try:
            status, data = self._request(
                self._tts_host,
                "POST",
                "/cognitiveservices/v1",
                {
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/ssml+xml",
                    "X-Microsoft-OutputFormat": OUTPUT_FORMAT,
                    "User-Agent": "hackrift-r2-06-tts",
                },
                ssml.encode("utf-8"),
            )
        except TimeoutError:
            raise InferenceFailure("tts", "tts_timeout") from None
        except (OSError, http.client.HTTPException):
            raise InferenceFailure("tts", "tts_request_failed") from None
        if status == 401 or status == 403:
            self._token = None  # Force re-auth on the next call.
            raise InferenceFailure("tts", "tts_authentication_failed")
        if status != 200:
            raise InferenceFailure("tts", "tts_synthesis_failed")
        if not data or len(data) > 4 * 1024 * 1024:
            raise InferenceFailure("tts", "tts_invalid_audio")
        return data


class _PromptCache:
    """Bounded LRU cache for static questionnaire audio only; thread-safe."""

    def __init__(self, max_entries):
        self.max_entries = max_entries
        self._store = {}
        self._lock = Lock()

    def get(self, key):
        with self._lock:
            if key not in self._store:
                return None
            value = self._store.pop(key)
            self._store[key] = value  # Mark most-recently used.
            return value

    def put(self, key, value):
        if self.max_entries <= 0:
            return
        with self._lock:
            self._store.pop(key, None)
            self._store[key] = value
            while len(self._store) > self.max_entries:
                self._store.pop(next(iter(self._store)))

    def clear(self):
        with self._lock:
            self._store.clear()


class AzureTtsAdapter:
    """Speak server-approved prompt text in the patient's confirmed language.

    Input: native-language text, confirmed language code, message kind.
    Action: map language to a tested voice and synthesize bounded MP3 audio,
            caching only static questionnaire prompts.
    Output: SpeechAudio with browser-compatible bytes and content-type, or an
            InferenceFailure the caller maps to a displayed-text fallback.
    """

    def __init__(
        self, client=None, *, voices=None, cache_entries=64, max_text=MAX_TEXT_LENGTH
    ):
        self.client = client or AzureSpeechClient()
        self.voices = dict(voices or VOICES)
        self.max_text = max_text
        self._cache = _PromptCache(cache_entries)

    def voice_for(self, language):
        # Input: language code | Action: explicit lookup | Output: (voice, locale).
        if language not in self.voices:
            raise InferenceFailure("tts", "tts_unsupported_language")
        return self.voices[language]

    def synthesize(self, text, language, kind="questionnaire", *, prompt_id=None):
        # Input: text/language/kind | Action: validate, cache, synthesize.
        # Output: SpeechAudio with browser audio bytes and content-type.
        if kind not in MESSAGE_KINDS:
            raise InferenceFailure("tts", "tts_unsupported_message_kind")
        if not isinstance(text, str) or not text.strip():
            raise InferenceFailure("tts", "tts_empty_text")
        if len(text) > self.max_text:
            raise InferenceFailure("tts", "tts_text_too_long")
        voice, locale = self.voice_for(language)

        cacheable = kind in CACHEABLE_KINDS and prompt_id is not None
        # Text digest in the key: revised wording under the same prompt_id never
        # replays stale audio.
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cache_key = (language, voice, prompt_id, digest) if cacheable else None
        if cache_key is not None:
            hit = self._cache.get(cache_key)
            if hit is not None:
                return SpeechAudio(
                    hit, CONTENT_TYPE, voice, locale, language, kind, 0.0, cached=True
                )

        started = time.perf_counter()
        audio = self.client.synthesize(text, voice, locale)
        result = SpeechAudio(
            audio,
            CONTENT_TYPE,
            voice,
            locale,
            language,
            kind,
            time.perf_counter() - started,
        )
        if cache_key is not None:
            self._cache.put(cache_key, audio)
        return result

    def clear_cache(self):
        self._cache.clear()
