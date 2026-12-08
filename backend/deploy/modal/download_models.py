"""Explicit CPU-only, resumable preparation of the persistent model Volume."""

import json
from datetime import UTC, datetime
from pathlib import Path

import modal

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-model-download")
weights = modal.Volume.from_name("voice-survey-models")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("huggingface-hub==0.36.0")
    .env({"HF_HUB_DISABLE_PROGRESS_BARS": "1", "HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_python_source("model_runtime")
    .add_local_file(
        BACKEND / "model_runtime" / "model-pins.json", "/opt/model-pins.json"
    )
)


@app.function(
    image=image,
    volumes={"/models": weights},
    gpu=None,
    cpu=2,
    memory=4096,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=1800,
    retries=0,
)
def prepare_models():
    import time

    from model_runtime.artifacts import prepare

    start = time.perf_counter()
    try:
        manifest = prepare()
        return {"seconds": round(time.perf_counter() - start, 3), **manifest}
    finally:
        # Persist verified files and incomplete download state even after a failure.
        weights.commit()


@app.local_entrypoint()
def main():
    result = prepare_models.remote()
    output = BACKEND.parent / ".cache" / "r2-02"
    output.mkdir(parents=True, exist_ok=True)
    result["completed_at_utc"] = datetime.now(UTC).isoformat()
    (output / "download-report.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2))
