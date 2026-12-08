"""Independent CPU-only SpeechBrain check using the prepared non-patient fixture."""

import json
from pathlib import Path

import modal

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-lid-smoke")
weights = modal.Volume.from_name("voice-survey-models")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libsndfile1")
    .pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-models.lock",
        extra_options="--require-hashes",
    )
    .env({"HF_HUB_OFFLINE": "1", "OMP_NUM_THREADS": "4"})
    .add_local_python_source("model_runtime")
    .add_local_file(BACKEND / "model_runtime/model-pins.json", "/opt/model-pins.json")
)


@app.function(
    image=image,
    volumes={"/models": weights},
    gpu=None,
    cpu=4,
    memory=4096,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=120,
    retries=0,
)
def check_lid():
    import resource

    from model_runtime.artifacts import check_prepared
    from model_runtime.runtime import test_language_id

    pins = check_prepared()
    result, classifier = test_language_id(
        Path("/models/fixtures") / pins["fixture"]["name"]
    )
    result["peak_python_rss_mib"] = round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1
    )
    result["gpu_allocated"] = False
    del classifier
    return result


@app.local_entrypoint()
def main():
    result = check_lid.remote()
    output = BACKEND.parent / ".cache/r2-02/lid-cpu-report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["success"]:
        raise SystemExit("CPU language-ID inference check failed")
