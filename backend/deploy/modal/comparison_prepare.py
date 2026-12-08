"""Explicit CPU-only caching and verification for the R2-03B comparison."""

import json
import time
from pathlib import Path

import modal

from deploy.modal.download_models import image as download_image

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03b-prepare")
weights = modal.Volume.from_name("voice-survey-models")
image = download_image.add_local_file(
    BACKEND / "benchmarks/r2_03b/model-pins.json", "/opt/comparison-pins.json"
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

    pins = json.loads(Path("/opt/comparison-pins.json").read_text())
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
        Path("/models/r2-03b-manifest.json").write_text(json.dumps(result, indent=2))
        return result
    finally:
        weights.commit()


@app.local_entrypoint()
def main(budget_usd: float = 0):
    if budget_usd <= 0:
        raise ValueError("Set the user's approved total --budget-usd before paid jobs")
    root = BACKEND.parent / ".cache/r2-03b"
    root.mkdir(parents=True, exist_ok=True)
    result = prepare.remote()
    (root / "download-report.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"All pinned artifacts verified in {result['seconds']} seconds")
