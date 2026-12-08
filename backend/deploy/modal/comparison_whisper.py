"""Separate CUDA/cuDNN image for genuine large-v3 FP16, never Turbo."""

from pathlib import Path

import modal

from modal_app import CUDA_IMAGE, weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03b-whisper")
image = (
    modal.Image.from_registry(CUDA_IMAGE, add_python="3.11")
    .apt_install("libgomp1")
    .pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-whisper.lock",
        extra_options="--require-hashes",
    )
    .env(
        {
            "HF_HUB_OFFLINE": "1",
            "HF_DATASETS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "OMP_NUM_THREADS": "4",
            "LD_LIBRARY_PATH": (
                "/usr/local/lib/python3.11/site-packages/nvidia/cublas/lib:"
                "/usr/local/lib/python3.11/site-packages/nvidia/cudnn/lib:"
                "/usr/local/nvidia/lib64:/usr/local/cuda/lib64"
            ),
        }
    )
    .add_local_python_source("benchmarks", "model_runtime")
    .add_local_file(
        BACKEND / "benchmarks/r2_03b/model-pins.json", "/opt/comparison-pins.json"
    )
)


@app.function(
    image=image,
    gpu="L4",
    cpu=4,
    memory=16384,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    volumes={"/models": weights},
    timeout=420,
    retries=0,
)
def compare(cases, audios):
    from benchmarks.r2_03b.runtime import whisper_comparison

    return whisper_comparison(cases, audios)


@app.local_entrypoint()
def main(budget_usd: float = 0):
    from benchmarks.r2_03b.local import run

    run(compare, budget_usd)
