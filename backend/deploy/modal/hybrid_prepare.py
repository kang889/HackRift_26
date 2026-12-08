"""CPU-only Qwen3-8B Q4_K_M caching; requires a successful Translator smoke."""

import json
import time
from pathlib import Path

import modal

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03c-prepare")
volume = modal.Volume.from_name("voice-survey-models")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("huggingface-hub==0.36.0")
    .env({"HF_HUB_DISABLE_PROGRESS_BARS": "1", "HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_python_source("model_runtime")
    .add_local_file(
        BACKEND / "benchmarks/r2_03c/model-pins.json", "/opt/hybrid-pins.json"
    )
)


@app.function(
    image=image,
    gpu=None,
    cpu=2,
    memory=4096,
    volumes={"/models": volume},
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=900,
    retries=0,
)
def prepare():
    from huggingface_hub import hf_hub_download

    from model_runtime.artifacts import verify_file

    pins = json.loads(Path("/opt/hybrid-pins.json").read_text())
    records = []
    before = time.perf_counter()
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
            "seconds": round(time.perf_counter() - before, 4),
        }
        Path("/models/r2-03c-manifest.json").write_text(json.dumps(result, indent=2))
        return result
    finally:
        volume.commit()


@app.local_entrypoint()
def main(budget_usd: float = 0):
    from benchmarks.r2_03c.protocol import require_translator_smoke

    if not 0 < budget_usd <= 2:
        raise ValueError("Explicit --budget-usd up to the approved US$2 is required")
    root = BACKEND.parent / ".cache/r2-03c"
    require_translator_smoke(root)
    result = prepare.remote()
    (root / "download-report.json").write_text(json.dumps(result, indent=2))
    print("All requested weights verified; existing weights preserved")
