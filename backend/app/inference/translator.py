"""Bidirectional Azure adapter around the tested R2-03C native-to-English client."""

import http.client
import json
import time
from urllib.parse import urlencode

from app.inference.types import InferenceFailure, TranslationResult
from benchmarks.r2_03c.translator import LANGUAGES, Translator


class AzureTranslatorAdapter:
    def __init__(self, client=None, *, client_factory=Translator, reverse_timeout=12):
        self._client = client
        self.client_factory = client_factory
        if reverse_timeout <= 0:
            raise ValueError("Positive Translator timeout required")
        self.reverse_timeout = reverse_timeout

    def _get_client(self):
        if self._client is None:
            try:
                self._client = self.client_factory()
            except (KeyError, ValueError, OSError):
                raise InferenceFailure(
                    "translator", "translator_configuration_error"
                ) from None
        return self._client

    def to_english(self, native_text, language):
        return self._translate(native_text, language, "en")

    def to_native(self, english_text, language):
        """For R1's later confirmation text; not an automatic confirmation or TTS."""
        return self._translate(english_text, "en", language)

    def _translate(self, text, source, target):
        started = time.perf_counter()
        if source not in LANGUAGES or target not in LANGUAGES:
            raise InferenceFailure("translator", "unsupported_language")
        if not isinstance(text, str) or not text.strip():
            raise InferenceFailure(
                "translator", "empty_translation_input", unresolved=True
            )
        if len(text) > 4000:
            raise InferenceFailure("translator", "translation_input_too_long")
        if source == target:
            return TranslationResult(
                text, 0.0, {"bypassed": True, "http_status": None}, text, source, target
            )
        client = self._get_client()
        if target == "en":
            # Preserve the tested transport unchanged, including endpoint allowlist,
            # secret handling, redirect rejection and its 12-second socket timeout.
            try:
                result = client.translate(text, source)
            except TimeoutError:
                raise InferenceFailure("translator", "translator_timeout") from None
            except (OSError, ValueError):
                raise InferenceFailure(
                    "translator", "translator_request_failed"
                ) from None
            if result.get("error"):
                code = (
                    "translator_timeout"
                    if result["error"] in {"TimeoutError", "timeout"}
                    else "translator_request_failed"
                )
                raise InferenceFailure("translator", code)
            status, output = result.get("http_status"), result.get("output")
        else:
            status, output = self._reverse(client, text, target)
        if status != 200:
            raise InferenceFailure("translator", "translator_http_failure")
        if not isinstance(output, str) or not output.strip() or len(output) > 8000:
            raise InferenceFailure("translator", "invalid_translation_response")
        return TranslationResult(
            output,
            time.perf_counter() - started,
            {
                "bypassed": False,
                "http_status": status,
                "source_code": LANGUAGES[source],
                "target_code": LANGUAGES[target],
            },
            text,
            source,
            target,
        )

    def _reverse(self, client, text, target):
        # Generalize only the tested client's previously fixed target direction.
        # Reuse its validated endpoint and matching key/region without logging them.
        query = urlencode(
            {
                "api-version": "3.0",
                "from": "en",
                "to": LANGUAGES[target],
                "textType": "plain",
            }
        )
        headers = {
            "Ocp-Apim-Subscription-Key": client.key,
            "Content-Type": "application/json; charset=UTF-8",
        }
        if client.region != "global":
            headers["Ocp-Apim-Subscription-Region"] = client.region
        connection = http.client.HTTPSConnection(
            client.host, timeout=self.reverse_timeout
        )
        try:
            connection.request(
                "POST",
                client.path + "?" + query,
                json.dumps([{"Text": text}], ensure_ascii=False).encode(),
                headers,
            )
            response = connection.getresponse()
            if response.status != 200:
                return response.status, None  # Never expose error bodies.
            body = json.loads(response.read(2 * 1024 * 1024))
            if len(body) != 1 or body[0]["translations"][0]["to"] != LANGUAGES[target]:
                raise ValueError("Wrong target language")
            return response.status, body[0]["translations"][0]["text"]
        except TimeoutError:
            raise InferenceFailure("translator", "translator_timeout") from None
        except (
            OSError,
            http.client.HTTPException,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
        ):
            raise InferenceFailure(
                "translator", "invalid_translation_response"
            ) from None
        finally:
            connection.close()
