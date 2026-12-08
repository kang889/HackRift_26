"""R2-02 standalone GPU smoke test; no FastAPI endpoints or deployment."""

import json
import time
from datetime import UTC, datetime
from pathlib import Path

import modal

BACKEND = Path(__file__).resolve().parent
app = modal.App("voice-survey-r2-02")
weights = modal.Volume.from_name("voice-survey-models")
CUDA_IMAGE = (
    "nvidia/cuda@sha256:"
    "5645fec64549cc35930eee9d85aafd2b0006c0c3f22632be5a1d85e2604e9749"
)
LLAMA_COMMIT = "073bb2c20b5b2c919469653214aaa1a9895816a2"
runtime_image = (
    modal.Image.from_registry(CUDA_IMAGE, add_python="3.11")
    .apt_install(
        "git",
        "cmake",
        "ninja-build",
        "build-essential",
        "libcurl4-openssl-dev",
        "ffmpeg",
        "libsndfile1",
        "ca-certificates",
    )
    .run_commands(
        "git init /opt/llama.cpp"
        " && git -C /opt/llama.cpp remote add origin"
        " https://github.com/ggml-org/llama.cpp.git"
        f" && git -C /opt/llama.cpp fetch --depth 1 origin {LLAMA_COMMIT}"
        " && git -C /opt/llama.cpp checkout --detach FETCH_HEAD"
        f' && test "$(git -C /opt/llama.cpp rev-parse HEAD)" = "{LLAMA_COMMIT}"',
        "ln -sf /usr/local/cuda/lib64/stubs/libcuda.so"
        " /usr/local/cuda/lib64/stubs/libcuda.so.1"
        " && cmake -S /opt/llama.cpp -B /opt/llama.cpp/build -G Ninja"
        " -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=89"
        " -DCMAKE_BUILD_TYPE=Release"
        " -DCMAKE_EXE_LINKER_FLAGS=-Wl,-rpath-link,/usr/local/cuda/lib64/stubs"
        " && cmake --build /opt/llama.cpp/build"
        " --target llama-server llama-mtmd-cli -j 4",
    )
    .pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-models.lock",
        extra_options="--require-hashes",
    )
    .env(
        {
            "HF_HUB_OFFLINE": "1",
            "HF_DATASETS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "OMP_NUM_THREADS": "4",
            "OPENBLAS_NUM_THREADS": "4",
        }
    )
)
image = runtime_image.add_local_python_source("model_runtime").add_local_file(
    BACKEND / "model_runtime/model-pins.json", "/opt/model-pins.json"
)


@app.function(
    image=image,
    gpu="L4",
    cpu=4,
    memory=16384,
    min_containers=0,
    max_containers=1,
    scaledown_window=60,
    volumes={"/models": weights},
    timeout=600,
    retries=0,
)
def smoke_test():
    from model_runtime.runtime import run_smoke

    return run_smoke()


@app.local_entrypoint()
def main():
    started = time.perf_counter()
    report = smoke_test.remote()
    report["local_remote_call_seconds"] = round(time.perf_counter() - started, 3)
    report["completed_at_utc"] = datetime.now(UTC).isoformat()
    output = BACKEND.parent / ".cache" / "r2-02"
    output.mkdir(parents=True, exist_ok=True)
    filename = datetime.now(UTC).strftime("smoke-%Y%m%dT%H%M%SZ.json")
    (output / filename).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Full output, server log and metrics: {output / filename}")
    print(
        json.dumps(
            {
                key: value
                for key, value in report.items()
                if key not in ("pins", "installed_packages", "meralion")
            },
            indent=2,
        )
    )
    print(
        json.dumps(
            {
                key: value
                for key, value in report["meralion"].items()
                if key != "server_log_tail"
            },
            indent=2,
        )
    )
    if not report["success"]:
        raise SystemExit("R2-02 actual inference failed; see saved report")
