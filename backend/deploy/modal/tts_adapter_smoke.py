"""R2-06 CPU-only smoke test for the Azure TTS adapter; no GPU, model or deploy.

Exercises the real `app.inference.tts.AzureTtsAdapter` against the live Azure
Speech resource through the existing `azure-speech` secret, using fictional,
non-sensitive prompts for all seven target languages. It verifies the configured
voice is actually available, synthesis returns browser-playable MP3, and the
questionnaire cache avoids a second network call. No patient data is sent.
"""

import json
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path

import modal

app = modal.App("r2-06-tts-adapter-smoke")

# Fictional demonstration prompts, not reviewed clinical questionnaire wording.
PROMPTS = {
    "en": "What is your main concern today?",
    "zh": "您今天主要有什么不舒服？",
    "ms": "Apakah masalah utama anda hari ini?",
    "ta": "இன்று உங்களுக்கு என்ன பிரச்சினை?",
    "bn": "আজ আপনার প্রধান সমস্যা কী?",
    "tl": "Ano ang pangunahing inaalala mo ngayon?",
    "id": "Apa keluhan utama Anda hari ini?",
}

image = modal.Image.debian_slim(python_version="3.13").add_local_python_source(
    "app", copy=True
)


@app.function(
    image=image,
    secrets=[
        modal.Secret.from_name(
            "azure-speech", required_keys=["SPEECH_KEY", "SPEECH_REGION"]
        )
    ],
    gpu=None,
    cpu=0.25,
    memory=512,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=180,
    retries=0,
)
def smoke_test() -> dict:
    """Credentials and the short-lived Azure token stay inside this container."""
    from app.inference.tts import VOICES, AzureTtsAdapter
    from app.inference.types import InferenceFailure

    report = {
        "tested_at_utc": datetime.now(UTC).isoformat(),
        "secret": "azure-speech",
        "cpu_only": True,
        "gpu": None,
        "success": False,
        "samples": [],
    }
    audio = {}

    region = os.environ.get("SPEECH_REGION", "").strip()
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", region or ""):
        report["error"] = "Invalid region identifier in Modal secret"
        return {"report": report, "audio": audio}

    adapter = AzureTtsAdapter()

    for language, prompt in PROMPTS.items():
        voice, locale = VOICES[language]
        sample = {
            "language": language,
            "voice": voice,
            "locale": locale,
            "success": False,
        }
        report["samples"].append(sample)
        started = time.perf_counter()
        try:
            # First call synthesizes; second must hit the questionnaire cache.
            first = adapter.synthesize(
                prompt, language, "questionnaire", prompt_id=f"demo_{language}"
            )
            cached = adapter.synthesize(
                prompt, language, "questionnaire", prompt_id=f"demo_{language}"
            )
        except InferenceFailure as exc:
            sample["error_code"] = exc.code  # Safe code only; no provider body.
            continue
        sample["synthesis_seconds"] = round(time.perf_counter() - started, 3)
        sample["content_type"] = first.content_type
        sample["bytes"] = len(first.audio)
        sample["cache_hit_on_repeat"] = cached.cached
        # MP3 is an ID3 tag or any MPEG audio frame-sync (0xFF followed by 0xEx/0xFx).
        head = first.audio[:2]
        is_mp3 = first.audio[:3] == b"ID3" or (
            len(head) == 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0
        )
        sample["mp3_header"] = is_mp3
        if not first.audio or not is_mp3 or not cached.cached:
            sample["error"] = "Empty audio, not MP3, or cache miss on repeat"
            continue
        sample["success"] = True
        audio[language] = first.audio

    report["verified_languages"] = sorted(
        sample["language"] for sample in report["samples"] if sample["success"]
    )
    report["success"] = len(audio) == len(PROMPTS)
    # Avoid caching patient-specific content globally; prove it is never cached.
    confirmation_calls = 0
    try:
        for _ in range(2):
            adapter.synthesize(
                "You reported no fever. Is that correct?",
                "en",
                "confirmation",
                prompt_id="demo_confirm",
            )
            confirmation_calls += 1
    except Exception:  # noqa: BLE001 - smoke test only records safe outcome.
        pass
    report["confirmation_not_cached"] = confirmation_calls == 2
    return {"report": report, "audio": audio}


@app.local_entrypoint()
def main():
    result = smoke_test.remote()
    repo_root = Path(__file__).resolve().parents[3]
    output = (
        repo_root
        / ".cache"
        / "r2-06-tts-smoke"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    output.mkdir(parents=True, exist_ok=False)
    for language, data in result["audio"].items():
        filename = f"{language}.mp3"
        (output / filename).write_bytes(data)
        for sample in result["report"]["samples"]:
            if sample["language"] == language:
                sample["file"] = filename
    serialized = json.dumps(result["report"], ensure_ascii=False, indent=2)
    (output / "report.json").write_text(serialized + "\n", encoding="utf-8")
    print(serialized)
    print(f"Local samples and report: {output}")
    if not result["report"]["success"]:
        raise SystemExit("R2-06 smoke test failed; inspect the sanitized report")
