"""One-shot CPU-only Azure Speech check; no application deployment or models."""

import http.client
import io
import json
import os
import re
import time
import wave
from datetime import UTC, datetime
from pathlib import Path
from xml.sax.saxutils import escape

import modal

app = modal.App("azure-tts-smoke")

# Fictional demonstration prompts, not reviewed clinical questionnaire content.
PROMPTS = {
    "en": ("en-SG-LunaNeural", "en-SG", "What is your main concern today?"),
    "zh": ("zh-CN-XiaoxiaoNeural", "zh-CN", "您今天主要有什么不舒服？"),
    "ms": ("ms-MY-YasminNeural", "ms-MY", "Apakah masalah utama anda hari ini?"),
    "ta": ("ta-SG-VenbaNeural", "ta-SG", "இன்று உங்களுக்கு என்ன பிரச்சினை?"),
}


def request(host: str, method: str, path: str, headers: dict, body=None) -> dict:
    """Return bounded HTTP results without logging headers, bodies or exceptions."""
    started = time.perf_counter()
    connection = http.client.HTTPSConnection(host, timeout=15)
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        data = response.read(4 * 1024 * 1024 + 1)
        return {
            "status": response.status,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "content_type": response.getheader("Content-Type", ""),
            "body": data if len(data) <= 4 * 1024 * 1024 else b"",
        }
    except (OSError, http.client.HTTPException):
        return {
            "status": None,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "content_type": "",
            "body": b"",
        }
    finally:
        connection.close()


@app.function(
    image=modal.Image.debian_slim(python_version="3.13"),
    secrets=[
        modal.Secret.from_name(
            "azure-speech", required_keys=["SPEECH_KEY", "SPEECH_REGION"]
        )
    ],
    gpu=None,
    cpu=0.125,
    memory=256,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=120,
    retries=0,
)
def smoke_test() -> dict:
    """Credentials and the short-lived Azure token stay inside this container."""
    report = {
        "tested_at_utc": datetime.now(UTC).isoformat(),
        "secret": "azure-speech",
        "cpu_only": True,
        "success": False,
        "samples": [],
    }
    audio = {}
    key = os.environ.get("SPEECH_KEY", "").strip()
    region = os.environ.get("SPEECH_REGION", "").strip()
    if not key or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", region):
        report["error"] = "Missing key or invalid region identifier in Modal secret"
        return {"report": report, "audio": audio}

    host = f"{region}.tts.speech.microsoft.com"
    voices_response = request(
        host,
        "GET",
        "/cognitiveservices/voices/list",
        {"Ocp-Apim-Subscription-Key": key},
    )
    report["voices_http_status"] = voices_response["status"]
    report["voices_latency_ms"] = voices_response["latency_ms"]
    if voices_response["status"] != 200:
        report["error"] = "Voice-list request failed; response body omitted"
        return {"report": report, "audio": audio}
    try:
        voices = json.loads(voices_response["body"])
        by_name = {voice["ShortName"]: voice for voice in voices}
    except (ValueError, KeyError, TypeError):
        report["error"] = "Invalid voice-list response"
        return {"report": report, "audio": audio}
    report["voice_count"] = len(by_name)

    token_response = request(
        f"{region}.api.cognitive.microsoft.com",
        "POST",
        "/sts/v1.0/issueToken",
        {"Ocp-Apim-Subscription-Key": key},
        b"",
    )
    report["token_http_status"] = token_response["status"]
    if token_response["status"] != 200 or not token_response["body"]:
        report["error"] = "Azure token exchange failed; response body omitted"
        return {"report": report, "audio": audio}
    token = token_response["body"].decode("utf-8").strip()

    for language, (candidate, locale, prompt) in PROMPTS.items():
        available = candidate in by_name
        alternatives = sorted(
            (
                voice
                for voice in voices
                if voice.get("Locale", "").startswith(f"{language}-")
                and voice.get("VoiceType") == "Neural"
                and voice.get("Status") == "GA"
            ),
            key=lambda voice: (voice["Locale"] != locale, voice["ShortName"]),
        )
        selected = by_name[candidate] if available else next(iter(alternatives), None)
        sample = {
            "language": language,
            "candidate": candidate,
            "candidate_available": available,
            "prompt": prompt,
            "success": False,
        }
        report["samples"].append(sample)
        if selected is None:
            sample["error"] = "No supported neural voice found for this language"
            continue
        sample["voice"] = selected["ShortName"]
        sample["locale"] = selected["Locale"]
        ssml = (
            '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            f'xml:lang="{escape(selected["Locale"])}">'
            f'<voice name="{escape(selected["ShortName"])}">'
            f"{escape(prompt)}</voice></speak>"
        )
        result = request(
            host,
            "POST",
            "/cognitiveservices/v1",
            {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "riff-16khz-16bit-mono-pcm",
                "User-Agent": "hackrift-azure-tts-smoke",
            },
            ssml.encode("utf-8"),
        )
        sample["http_status"] = result["status"]
        sample["synthesis_latency_ms"] = result["latency_ms"]
        sample["bytes"] = len(result["body"])
        if result["status"] != 200:
            sample["error"] = "Synthesis failed; response body omitted"
            continue
        try:
            with wave.open(io.BytesIO(result["body"]), "rb") as wav:
                pcm = wav.readframes(wav.getnframes())
                if (
                    wav.getnchannels() != 1
                    or wav.getsampwidth() != 2
                    or wav.getframerate() != 16000
                    or not pcm
                    or not any(pcm)
                ):
                    raise ValueError("Invalid or silent PCM")
                sample["duration_seconds"] = round(
                    wav.getnframes() / wav.getframerate(), 3
                )
        except (wave.Error, EOFError, ValueError):
            sample["error"] = "Response was not valid nonempty 16 kHz mono PCM WAV"
            continue
        sample["success"] = True
        audio[language] = result["body"]

    report["success"] = len(audio) == len(PROMPTS)
    return {"report": report, "audio": audio}


@app.local_entrypoint()
def main():
    result = smoke_test.remote()
    output = (
        Path(__file__).resolve().parents[3]
        / ".cache"
        / "azure-tts-smoke"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    output.mkdir(parents=True, exist_ok=False)
    for language, data in result["audio"].items():
        filename = f"{language}.wav"
        (output / filename).write_bytes(data)
        for sample in result["report"]["samples"]:
            if sample["language"] == language:
                sample["file"] = filename
    serialized = json.dumps(result["report"], ensure_ascii=False, indent=2)
    (output / "report.json").write_text(serialized + "\n", encoding="utf-8")
    print(serialized)
    print(f"Local samples and report: {output}")
    if not result["report"]["success"]:
        raise SystemExit("Smoke test failed; inspect the sanitized report")
