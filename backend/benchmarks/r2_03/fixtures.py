"""Synthetic fixture synthesis only; never returns Azure credentials."""

import hashlib
import http.client
import io
import json
import os
import re
import time
import wave
from xml.sax.saxutils import escape


def request(host, method, path, headers, body=None):
    started = time.perf_counter()
    connection = http.client.HTTPSConnection(host, timeout=15)
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        data = response.read(2 * 1024 * 1024 + 1)
        return response.status, data, round(time.perf_counter() - started, 4)
    except (OSError, http.client.HTTPException):
        return None, b"", round(time.perf_counter() - started, 4)
    finally:
        connection.close()


def synthesize(cases):
    key = os.environ["SPEECH_KEY"].strip()
    region = os.environ["SPEECH_REGION"].strip()
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", region):
        raise ValueError("Invalid Speech region identifier")
    host = f"{region}.tts.speech.microsoft.com"
    status, body, _ = request(
        host,
        "GET",
        "/cognitiveservices/voices/list",
        {"Ocp-Apim-Subscription-Key": key},
    )
    if status != 200:
        raise RuntimeError(f"Voice list HTTP {status}; body omitted")
    voices = {item["ShortName"]: item for item in json.loads(body)}
    status, body, _ = request(
        f"{region}.api.cognitive.microsoft.com",
        "POST",
        "/sts/v1.0/issueToken",
        {"Ocp-Apim-Subscription-Key": key},
        b"",
    )
    if status != 200:
        raise RuntimeError(f"STS HTTP {status}; body omitted")
    token = body.decode().strip()
    manifest, audio = [], {}
    for case in cases:
        voice = case["preferred_voice"]
        if voice not in voices:
            voice = case["primary_voice"]
        if voice not in voices:
            raise RuntimeError(f"No requested voice available for {case['language']}")
        ssml = (
            '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            f'xml:lang="{voices[voice]["Locale"]}"><voice name="{voice}">'
            f'<prosody rate="{case["rate"]}">{escape(case["utterance"])}</prosody>'
            "</voice></speak>"
        )
        status, data, latency = request(
            host,
            "POST",
            "/cognitiveservices/v1",
            {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "riff-16khz-16bit-mono-pcm",
                "User-Agent": "hackrift-r2-03-synthetic-benchmark",
            },
            ssml.encode("utf-8"),
        )
        if status != 200:
            raise RuntimeError(f"{case['id']}: synthesis HTTP {status}; body omitted")
        with wave.open(io.BytesIO(data), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (
                1,
                2,
                16000,
            ):
                raise ValueError(f"{case['id']}: invalid audio format")
            duration = wav.getnframes() / wav.getframerate()
            if not 1 <= duration <= 20 or not any(wav.readframes(wav.getnframes())):
                raise ValueError(f"{case['id']}: empty/silent or oversized duration")
        audio[case["id"]] = data
        manifest.append(
            {
                "id": case["id"],
                "voice": voice,
                "rate": case["rate"],
                "duration_seconds": round(duration, 4),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "http_status": status,
                "synthesis_seconds": latency,
            }
        )
        print(f"Synthetic fixture ready: {case['id']} ({duration:.2f}s)", flush=True)
    return {"manifest": manifest, "audio": audio}
