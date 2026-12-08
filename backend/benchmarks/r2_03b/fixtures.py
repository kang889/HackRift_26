"""Verify immutable fixture identity and WAV metadata without modifying references."""

import hashlib
import io
import json
import wave
from pathlib import Path

from benchmarks.r2_03.corpus import build_corpus


def load_verified(root, corpus_name="corpus.json"):
    root = Path(root)
    corpus = json.loads((root / corpus_name).read_text(encoding="utf-8"))
    manifest = json.loads((root / "fixture-manifest.json").read_text(encoding="utf-8"))
    cases = corpus["cases"]
    records = {item["id"]: item for item in manifest["manifest"]}
    if len(records) != len(cases) or set(records) != {case["id"] for case in cases}:
        raise ValueError("Fixture manifest and references disagree")
    audios, verification = {}, []
    for case in cases:
        data = (root / "audio" / f"{case['id']}.wav").read_bytes()
        record = records[case["id"]]
        digest = hashlib.sha256(data).hexdigest()
        if digest != record["sha256"] or len(data) != record["bytes"]:
            raise ValueError(f"Audio changed: {case['id']}")
        with wave.open(io.BytesIO(data), "rb") as audio:
            if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (
                16000,
                1,
                2,
            ):
                raise ValueError("Expected 16 kHz mono 16-bit PCM WAV")
            duration = audio.getnframes() / 16000
            pcm = audio.readframes(audio.getnframes())
            if not any(pcm) or not 1 <= duration <= 30:
                raise ValueError("Silent, empty or overlong fixture")
        if abs(duration - record["duration_seconds"]) > 0.001:
            raise ValueError("Audio duration changed")
        audios[case["id"]] = data
        verification.append(
            {
                "id": case["id"],
                "sha256": digest,
                "duration_seconds": duration,
                "bytes": len(data),
                "reference_sha256": hashlib.sha256(
                    case["utterance"].encode()
                ).hexdigest(),
                "reference_review": (
                    "Synthesis-input reference; listening review pending"
                ),
            }
        )
    return corpus, audios, verification


def existing_fixtures(root):
    corpus, audios, verification = load_verified(root)
    if corpus != build_corpus():
        raise ValueError("Original predeclared references changed")
    if len(corpus["cases"]) != 24:
        raise ValueError("Expected the original 24 fixtures")
    return corpus, audios, verification
