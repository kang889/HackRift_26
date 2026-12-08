"""Generate R2-03's fictional Azure TTS fixtures on CPU only."""

import json
from pathlib import Path

import modal

app = modal.App("voice-survey-r2-03-fixtures")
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
    timeout=600,
    retries=0,
)
def generate(cases):
    from benchmarks.r2_03.fixtures import synthesize

    return synthesize(cases)


@app.local_entrypoint()
def main():
    from benchmarks.r2_03.corpus import build_corpus

    root = Path.cwd().parent / ".cache/r2-03"
    corpus = build_corpus()
    root.mkdir(parents=True, exist_ok=True)
    (root / "corpus.json").write_text(
        json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    result = generate.remote(corpus["cases"])
    (root / "audio").mkdir(exist_ok=True)
    for key, data in result.pop("audio").items():
        (root / "audio" / f"{key}.wav").write_bytes(data)
    (root / "fixture-manifest.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print(f"Saved {len(result['manifest'])} synthetic clips locally: {root}")
