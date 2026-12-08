"""Add 18 synthetic non-patient clips without regenerating the original audio."""

import json
from pathlib import Path

import modal

app = modal.App("voice-survey-r2-03b-fixtures")
image = modal.Image.debian_slim(python_version="3.11").add_local_python_source(
    "benchmarks"
)


@app.function(
    image=image,
    gpu=None,
    cpu=0.125,
    memory=256,
    secrets=[
        modal.Secret.from_name(
            "azure-speech", required_keys=["SPEECH_KEY", "SPEECH_REGION"]
        )
    ],
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=300,
    retries=0,
)
def generate(cases):
    from benchmarks.r2_03.fixtures import synthesize

    return synthesize(cases)


@app.local_entrypoint()
def main(budget_usd: float = 0):
    from benchmarks.r2_03b.corpus import extra_cases
    from benchmarks.r2_03b.fixtures import existing_fixtures, load_verified

    if not 0 < budget_usd <= 2:
        raise ValueError("Set the user's approved total --budget-usd before paid jobs")
    root = Path.cwd().parent / ".cache/r2-03b"
    existing_fixtures(Path.cwd().parent / ".cache/r2-03")
    cases = extra_cases()
    if (root / "fixture-manifest.json").exists():
        old, _, _ = load_verified(root)
        if old["cases"] != cases:
            raise ValueError("Existing extra fixtures have different references")
        print("Reusing the 18 verified additional fixtures")
        return
    root.mkdir(parents=True, exist_ok=True)
    (root / "corpus.json").write_text(
        json.dumps({"cases": cases}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    result = generate.remote(cases)
    (root / "audio").mkdir(exist_ok=True)
    for key, data in result.pop("audio").items():
        (root / "audio" / f"{key}.wav").write_bytes(data)
    (root / "fixture-manifest.json").write_text(json.dumps(result, indent=2))
    print(f"Added {len(cases)} synthetic clips; no original audio changed")
