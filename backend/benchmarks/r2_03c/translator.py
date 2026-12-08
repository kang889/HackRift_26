"""Azure Translator v3 REST, with explicit source language and no secret logging."""

import http.client
import json
import os
import re
import time
from urllib.parse import urlencode, urlsplit

LANGUAGES = {
    "en": "en",
    "zh": "zh-Hans",
    "ms": "ms",
    "ta": "ta",
    "bn": "bn",
    "tl": "fil",
    "id": "id",
}
AZURE_TRANSLATOR_HOSTS = {
    "api.cognitive.microsofttranslator.com",
    "api-apc.cognitive.microsofttranslator.com",
    "api-eur.cognitive.microsofttranslator.com",
    "api-nam.cognitive.microsofttranslator.com",
}


def clean_setting(value):
    value = value.strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1].strip()
    return value


def endpoint_parts(endpoint):
    parsed = urlsplit(clean_setting(endpoint))
    host = parsed.hostname or ""
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.port not in (None, 443)
        or not (
            host in AZURE_TRANSLATOR_HOSTS
            or host.endswith(".cognitiveservices.azure.com")
        )
    ):
        raise ValueError("Translator endpoint must be an official Azure HTTPS endpoint")
    base = parsed.path.rstrip("/")
    if base.endswith("/translate"):
        path = base
    elif base:
        path = base + "/translate"
    elif host.endswith(".cognitiveservices.azure.com"):
        path = "/translator/text/v3.0/translate"
    else:
        path = "/translate"
    if path not in ("/translate", "/translator/text/v3.0/translate"):
        raise ValueError("Unsupported Translator endpoint path")
    return host, path


class Translator:
    def __init__(self):
        self.host, self.path = endpoint_parts(os.environ["TRANSLATOR_ENDPOINT"])
        self.key = clean_setting(os.environ["TRANSLATOR_KEY"])
        self.region = clean_setting(os.environ["TRANSLATOR_REGION"])
        if not self.key or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", self.region):
            raise ValueError("Missing Translator key or invalid region identifier")

    def translate(self, text, language):
        before = time.perf_counter()
        if language == "en":
            return {
                "output": text,
                "http_status": None,
                "bypassed": True,
                "seconds": 0.0,
                "characters": 0,
            }
        if language not in LANGUAGES or not isinstance(text, str) or not text.strip():
            return {
                "output": "",
                "http_status": None,
                "error": "invalid input",
                "seconds": 0.0,
                "characters": 0,
            }
        if len(text) > 4000:
            raise ValueError("Experimental translation text exceeds limit")
        headers = {
            "Ocp-Apim-Subscription-Key": self.key,
            "Content-Type": "application/json; charset=UTF-8",
        }
        if self.region != "global":
            headers["Ocp-Apim-Subscription-Region"] = self.region
        query = urlencode(
            {
                "api-version": "3.0",
                "from": LANGUAGES[language],
                "to": "en",
                "textType": "plain",
            }
        )
        result = {"characters": len(text), "bypassed": False, "output": ""}
        connection = http.client.HTTPSConnection(self.host, timeout=12)
        try:
            # HTTPSConnection does not follow redirects, so credentials cannot
            # accidentally be forwarded to a different origin.
            connection.request(
                "POST",
                self.path + "?" + query,
                json.dumps([{"Text": text}], ensure_ascii=False).encode(),
                headers,
            )
            response = connection.getresponse()
            result["http_status"] = response.status
            data = response.read(2 * 1024 * 1024)
            if response.status == 200:
                body = json.loads(data)
                if len(body) != 1 or body[0]["translations"][0]["to"] != "en":
                    raise ValueError("Unexpected translation response shape")
                result["output"] = body[0]["translations"][0]["text"]
            else:
                result["error"] = "HTTP failure; body omitted"
                try:
                    code = str(json.loads(data).get("error", {}).get("code", ""))
                    if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", code):
                        result["azure_error_code"] = code
                except (ValueError, AttributeError):
                    pass
        except (
            OSError,
            http.client.HTTPException,
            ValueError,
            KeyError,
            IndexError,
        ) as exc:
            result.update(
                http_status=result.get("http_status"), error=type(exc).__name__
            )
        finally:
            connection.close()
        result["seconds"] = round(time.perf_counter() - before, 4)
        return result


def supported_languages():
    connection = http.client.HTTPSConnection(
        "api.cognitive.microsofttranslator.com", timeout=12
    )
    try:
        connection.request("GET", "/languages?api-version=3.0&scope=translation")
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(
                f"Public Translator language-list HTTP {response.status}"
            )
        available = json.loads(response.read(1024 * 1024))["translation"]
        return {code: LANGUAGES[code] in available for code in LANGUAGES}
    finally:
        connection.close()
