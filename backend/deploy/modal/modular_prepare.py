"""CPU-only, pinned Whisper/Qwen preparation; preserves R2-02 and other weights."""

import json
import time
from pathlib import Path

import modal

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03b-modular-prepare")
weights = modal.Volume.from_name("voice-survey-models")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("huggingface-hub==0.36.0")
    .env({"HF_HUB_DISABLE_PROGRESS_BARS": "1", "HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_python_source("model_runtime")
    .add_local_file(
        BACKEND / "benchmarks/r2_03b/modular-pins.json", "/opt/modular-pins.json"
    )
)


@app.function(
    image=image,
    gpu=None,
    cpu=2,
    memory=4096,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    volumes={"/models": weights},
    timeout=900,
    retries=0,
)
def prepare():
    from huggingface_hub import hf_hub_download

    from model_runtime.artifacts import verify_file

    pins = json.loads(Path("/opt/modular-pins.json").read_text())
    started = time.perf_counter()
    records = []
    try:
        for model in pins["models"].values():
            directory = Path("/models") / model["directory"]
            for artifact in model["files"]:
                path = directory / artifact["name"]
                try:
                    verify_file(path, artifact)
                    action = "reused"
                except ValueError:
                    path = Path(
                        hf_hub_download(
                            model["repo"],
                            artifact["name"],
                            revision=model["revision"],
                            local_dir=str(directory),
                            force_download=path.exists(),
                        )
                    )
                    verify_file(path, artifact)
                    action = "downloaded"
                records.append({"path": str(path), "action": action, **artifact})
                print(f"Verified {path.name}: {action}", flush=True)
        result = {
            "pins": pins,
            "verified_files": records,
            "seconds": round(time.perf_counter() - started, 4),
        }
        Path("/models/r2-03b-modular-manifest.json").write_text(
            json.dumps(result, indent=2)
        )
        # Existing label map is authoritative for additional LID language codes.
        labels = Path("/models/voxlingua107/label_encoder.txt").read_text()
        result["additional_lid_labels"] = [
            line
            for line in labels.splitlines()
            if any(f"'{code}:" in line for code in ("bn", "tl", "id"))
        ]
        return result
    finally:
        weights.commit()


@app.local_entrypoint()
def main(budget_usd: float = 0):
    if not 0 < budget_usd <= 2:
        raise ValueError("Explicit approved --budget-usd (maximum 2) required")
    root = BACKEND.parent / ".cache/r2-03b"
    root.mkdir(parents=True, exist_ok=True)
    result = prepare.remote()
    (root / "modular-download-report.json").write_text(json.dumps(result, indent=2))
    print(f"Pinned Whisper and Qwen files verified in {result['seconds']} seconds")
    print(result["additional_lid_labels"])
