"""Isolated resident Whisper/Qwen benchmark, never a persistent deployment."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import modal

from modal_app import runtime_image, weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03b-modular")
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
)


@app.cls(
    image=image,
    gpu="L4",
    cpu=4,
    memory=16384,
    min_containers=0,
    max_containers=1,
    scaledown_window=60,
    volumes={"/models": weights},
    timeout=1800,
    retries=0,
)
class ModularBenchmark:
    @modal.enter()
    def initialize(self):
        from benchmarks.r2_03b.modular import ResidentSession

        self.session = ResidentSession()
        try:
            self.session.start()
        except Exception:
            self.session.close()
            raise

    @modal.method()
    def batch(self, cases, audios):
        result = self.session.batch(cases, audios)
        result["resource_snapshot"] = self.session.resource_snapshot()
        return result

    @modal.method()
    def probe(self):
        return self.session.probe()

    @modal.method()
    def profile(self, cases, audios):
        return self.session.profile(cases, audios)

    @modal.method()
    def finish(self):
        return self.session.close()

    @modal.exit()
    def cleanup(self):
        if hasattr(self, "session"):
            self.session.close()


@app.function(image=image, gpu=None, cpu=0.125, memory=1024, timeout=180, retries=0)
def check_runtime():
    import ctypes
    import importlib.metadata

    import ctranslate2
    import speechbrain

    ctypes.CDLL("libcudnn.so.9")
    ctypes.CDLL("libcublas.so.12")
    return {
        "ctranslate2": ctranslate2.__version__,
        "speechbrain": speechbrain.__version__,
        "faster-whisper": importlib.metadata.version("faster-whisper"),
        "cuda_libraries_loaded": True,
    }


@app.local_entrypoint()
def main(budget_usd: float = 0, check_image: bool = False, profile_only: bool = False):
    from benchmarks.r2_03b.fixtures import existing_fixtures, load_verified

    if not 0 < budget_usd <= 2:
        raise ValueError("Explicit approved --budget-usd (maximum 2) required")
    if check_image:
        print(check_runtime.remote())
        return
    root = BACKEND.parent / ".cache/r2-03b"
    original, audio, verify = existing_fixtures(BACKEND.parent / ".cache/r2-03")
    fresh, fresh_audio, fresh_verify = load_verified(
        BACKEND.parent / ".cache/r2-03-repair", "holdout.json"
    )
    extra, extra_audio, extra_verify = load_verified(root)
    audio.update(fresh_audio)
    audio.update(extra_audio)
    cohorts = {
        "development": original["cases"],
        "evaluation": fresh["cases"] + extra["cases"],
    }
    if profile_only:
        all_cases = original["cases"] + fresh["cases"] + extra["cases"]
        selected = [
            max(
                (c for c in all_cases if c["language"] == language),
                key=lambda c: len(audio[c["id"]]),
            )
            for language in ("en", "zh", "ms", "ta", "bn", "tl", "id")
        ]
        result = ModularBenchmark().profile.remote(
            selected, {case["id"]: audio[case["id"]] for case in selected}
        )
        (root / "modular-resource-profile.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(result["final"], indent=2))
        return
    report = {
        "budget_usd": budget_usd,
        "verification": verify + fresh_verify + extra_verify,
        "cohorts": {},
    }
    # Freeze every relevant source before any inference or viewing test outputs.
    sources = {}
    for filename in ("prompts.py", "validation.py", "modular.py", "corpus.py"):
        sources[filename] = hashlib.sha256(
            (BACKEND / "benchmarks/r2_03b" / filename).read_bytes()
        ).hexdigest()
    report["frozen_source_sha256"] = sources
    (root / "modular-protocol.json").write_text(json.dumps(report, indent=2))
    references = {"cohorts": cohorts}
    reference_data = json.dumps(references, ensure_ascii=False, indent=2) + "\n"
    (root / "modular-references.json").write_text(reference_data, encoding="utf-8")
    report["references_sha256"] = hashlib.sha256(reference_data.encode()).hexdigest()
    runner = ModularBenchmark()
    started = time.perf_counter()
    try:
        for cohort, cases in cohorts.items():
            ordered = []
            languages = list(dict.fromkeys(case["language"] for case in cases))
            for index in range(6):
                for language in languages:
                    ordered.append(
                        [c for c in cases if c["language"] == language][index]
                    )
            # Stages C/E intentionally receive their correct native/English input.
            # No other stage is passed those strings by the runtime prompt functions.
            before = time.perf_counter()
            report["cohorts"][cohort] = runner.batch.remote(
                ordered, {case["id"]: audio[case["id"]] for case in ordered}
            )
            report["cohorts"][cohort]["rpc_seconds"] = round(
                time.perf_counter() - before, 4
            )
            (root / "modular-results.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        before = time.perf_counter()
        report["warm_probe"] = runner.probe.remote()
        if (
            report["warm_probe"]["container_identity"]
            != report["cohorts"]["evaluation"]["container_identity"]
        ):
            raise RuntimeError(
                "Warm probe used a replacement container; do not report it as warm"
            )
        report["warm_probe_rpc_seconds"] = round(time.perf_counter() - before, 4)
    finally:
        report["final"] = runner.finish.remote()
        report["local_lifecycle_seconds"] = round(time.perf_counter() - started, 4)
        report["completed_at_utc"] = datetime.now(UTC).isoformat()
        (root / "modular-results.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print("Actual modular benchmark results saved:", root / "modular-results.json")
    print(json.dumps(report["final"], indent=2))
