"""Temporary L4 experiment, gated by Translator smoke and frozen configuration."""

import json
import time
from pathlib import Path

import modal

from modal_app import runtime_image, weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03c-hybrid")
image = (
    runtime_image.pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-whisper.lock",
        extra_options="--require-hashes",
    )
    .env(
        {
            "LD_LIBRARY_PATH": (
                "/usr/local/lib/python3.11/site-packages/nvidia/cublas/lib:"
                "/usr/local/lib/python3.11/site-packages/nvidia/cudnn/lib:"
                "/usr/local/nvidia/lib64:/usr/local/cuda/lib64"
            )
        }
    )
    .add_local_python_source("benchmarks", "model_runtime", "modal_app")
    .add_local_file(BACKEND / "model_runtime/model-pins.json", "/opt/model-pins.json")
    .add_local_file(
        BACKEND / "benchmarks/r2_03b/modular-pins.json", "/opt/modular-pins.json"
    )
    .add_local_file(
        BACKEND / "benchmarks/r2_03c/model-pins.json", "/opt/hybrid-pins.json"
    )
)


@app.function(
    image=image,
    gpu="L4",
    cpu=4,
    memory=16384,
    volumes={"/models": weights},
    secrets=[
        modal.Secret.from_name(
            "azure-translator",
            required_keys=[
                "TRANSLATOR_KEY",
                "TRANSLATOR_REGION",
                "TRANSLATOR_ENDPOINT",
            ],
        )
    ],
    min_containers=0,
    max_containers=1,
    scaledown_window=60,
    timeout=1500,
    retries=0,
)
def benchmark(cohorts, audios, cached_asr, frozen_sources):
    from benchmarks.r2_03c.runtime import HybridSession

    session = HybridSession()
    output = Path("/models/benchmark-results/r2-03c/report.json")
    output.parent.mkdir(parents=True, exist_ok=True)

    def checkpoint(report, completed=False):
        report["frozen_sources"] = frozen_sources
        report["completed"] = completed
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        weights.commit()

    session.checkpoint_callback = checkpoint
    try:
        session.start()
        result = session.run(cohorts, audios, cached_asr)
        checkpoint(result, completed=True)
        return result
    finally:
        session.close()


@app.local_entrypoint()
def main(budget_usd: float = 0):
    from benchmarks.r2_03b.fixtures import existing_fixtures, load_verified
    from benchmarks.r2_03c.protocol import check_frozen, require_translator_smoke

    if not 0 < budget_usd <= 2:
        raise ValueError("Explicit approved --budget-usd (maximum 2) required")
    root = BACKEND.parent / ".cache/r2-03c"
    require_translator_smoke(root)
    protocol = check_frozen(BACKEND, root)
    original, _, first_verify = existing_fixtures(BACKEND.parent / ".cache/r2-03")
    previous_fresh, _, second_verify = load_verified(
        BACKEND.parent / ".cache/r2-03-repair", "holdout.json"
    )
    extra, _, third_verify = load_verified(BACKEND.parent / ".cache/r2-03b")
    fresh, audios, fresh_verify = load_verified(root)
    regression = original["cases"] + previous_fresh["cases"] + extra["cases"]
    old_bytes = (BACKEND.parent / ".cache/r2-03b/modular-results.json").read_bytes()
    import hashlib

    review = json.loads(
        (BACKEND / "benchmarks/r2_03b/modular-review.json").read_text(encoding="utf-8")
    )
    if hashlib.sha256(old_bytes).hexdigest() != review["raw_results_sha256"]:
        raise ValueError("Prior ASR evidence changed; do not reuse the old benchmark")
    old = json.loads(old_bytes)
    cached = {
        row["id"]: row["A"]
        for cohort in old["cohorts"].values()
        for row in cohort["cases"]
    }
    for case in regression:
        if case["id"] not in cached:
            raise ValueError("Missing completed prior Whisper result")
        case["expected_status_c"] = (
            "insufficient_detail" if case["expected_status"] == "vague" else "complete"
        )
    cohorts = {"regression": regression, "evaluation": fresh["cases"]}
    (root / "all-references.json").write_text(
        json.dumps({"cohorts": cohorts}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    before = time.perf_counter()
    result = benchmark.remote(
        cohorts,
        audios,
        cached,
        {name: item["sha256"] for name, item in protocol["sources"].items()},
    )
    result.update(
        local_rpc_seconds=round(time.perf_counter() - before, 4),
        frozen_sources={k: v["sha256"] for k, v in protocol["sources"].items()},
        fixture_verification=first_verify + second_verify + third_verify + fresh_verify,
    )
    (root / "raw-results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("Actual R2-03C outputs saved:", root / "raw-results.json")
    print(json.dumps(result["final"]["resources"], indent=2))
