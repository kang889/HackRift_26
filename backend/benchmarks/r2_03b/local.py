"""Local fixture allowlist and output persistence for ephemeral Modal runs."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from benchmarks.r2_03b.corpus import inference_cases
from benchmarks.r2_03b.fixtures import existing_fixtures, load_verified


def inputs():
    cache = Path.cwd().parent / ".cache"
    original, original_audio, verified = existing_fixtures(cache / "r2-03")
    extra, extra_audio, extra_verified = load_verified(cache / "r2-03b")
    references = original["cases"] + extra["cases"]
    audios = original_audio | extra_audio
    ordered = []
    for index in range(6):
        for language in ("en", "zh", "ms", "ta", "bn", "tl", "id"):
            ordered.append([c for c in references if c["language"] == language][index])
    if len(ordered) != 42 or len(audios) != 42:
        raise ValueError("Expected 42 identical verified fixtures per model")
    verification = verified + extra_verified
    path = cache / "r2-03b"
    (path / "verification.json").write_text(json.dumps(verification, indent=2) + "\n")
    return path, inference_cases(ordered), audios, references


def run(function, budget_usd):
    if not 0 < budget_usd <= 1:
        raise ValueError(
            "Use the approved conservative operating ceiling: --budget-usd 1"
        )
    root, cases, audios, references = inputs()
    before = time.perf_counter()
    result = function.remote(cases, audios)
    result["cold_rpc_seconds_including_all_inference"] = round(
        time.perf_counter() - before, 4
    )
    result["completed_at_utc"] = datetime.now(UTC).isoformat()
    reference_text = json.dumps(references, ensure_ascii=False, indent=2) + "\n"
    (root / "all-references.json").write_text(reference_text, encoding="utf-8")
    result["references_sha256"] = hashlib.sha256(reference_text.encode()).hexdigest()
    filename = (
        "whisper-results.json"
        if len(result["models"]) == 1
        else "meralion-results.json"
    )
    (root / filename).write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Actual speech-only results saved: {root / filename}")
    for model in result["models"]:
        print(model["name"], json.dumps(model["final"]["resources"]))
