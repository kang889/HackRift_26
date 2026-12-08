"""R2-05 two-clip integration check; existing cached models, no deployment."""

import hashlib
import json
from pathlib import Path

import modal

from modal_app import runtime_image, weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-05-adapter-smoke")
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
    .add_local_python_source("app", "benchmarks", "model_runtime", "modal_app")
    .add_local_file(
        BACKEND / "benchmarks/r2_03b/modular-pins.json", "/opt/modular-pins.json"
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
    scaledown_window=2,
    timeout=180,
    retries=0,
)
def smoke(audios):
    import subprocess
    from dataclasses import asdict

    from app.audio import AudioPreprocessor
    from app.inference.runtime import CachedInferenceRuntime
    from app.inference.types import ExpectedField, QuestionContext
    from app.language_id import SessionLanguageState

    report = {
        "kind": "two fictional clips; integration only, not accuracy benchmark",
        "model_downloads": False,
        "cases": [],
    }
    runtime = CachedInferenceRuntime(pins_path="/opt/modular-pins.json")
    try:
        runtime.start()
        report["startup"] = runtime.startup_metadata
        definitions = [
            (
                "en_medication",
                "en",
                QuestionContext(
                    "medicines",
                    "Which medicine do you take, at what dose and how often?",
                    (
                        ExpectedField(
                            "medication_name",
                            "Specific medicine name",
                            "medication_name",
                        ),
                        ExpectedField("dosage", "Amount and unit", "dose"),
                        ExpectedField("frequency", "How often used", "frequency"),
                    ),
                ),
            ),
            (
                "zh_allergy",
                "zh",
                QuestionContext(
                    "allergies",
                    "What medicine are you allergic to and what reaction occurs?",
                    (
                        ExpectedField("allergen", "Reported drug allergen", "allergen"),
                        ExpectedField("reaction", "Reported reaction", "reaction"),
                    ),
                ),
            ),
        ]
        for case_id, language, question in definitions:
            audio = AudioPreprocessor().normalize(audios[case_id], "audio/wav")
            result = runtime.service.process(
                audio,
                SessionLanguageState("fictional-smoke", language, 1, "manual"),
                question,
            )
            report["cases"].append({"fixture": case_id, **asdict(result)})
        report["reverse_translation"] = asdict(
            runtime.service.translator.to_native(
                "You reported an allergy to penicillin. Is that correct?", "zh"
            )
        )
        report["models_resident_together"] = (
            runtime.whisper_engine.process.is_alive()
            and runtime.qwen_process.poll() is None
        )
        report["device_vram_mib_at_probe"] = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
        report["transport_and_shape_pass"] = all(
            case["interpretation"] is not None
            and not case["patient_confirmed"]
            and not case["accepted_record"]
            and case["requires_confirmation"]
            for case in report["cases"]
        )
    except Exception as exc:
        report["transport_and_shape_pass"] = False
        report["error_code"] = getattr(exc, "code", type(exc).__name__)
    finally:
        runtime.close()
        report["model_processes_closed"] = (
            runtime.qwen_process is None and runtime.whisper_engine is None
        )
        Path("/models/r2-05-smoke.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        )
        weights.commit()
    return report


@app.local_entrypoint()
def main():
    root = BACKEND.parent / ".cache/r2-03"
    manifest = json.loads((root / "fixture-manifest.json").read_text())["manifest"]
    audio = {}
    for case_id in ("en_medication", "zh_allergy"):
        record = next(item for item in manifest if item["id"] == case_id)
        data = (root / "audio" / (case_id + ".wav")).read_bytes()
        if hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise ValueError("Existing synthetic fixture changed")
        audio[case_id] = data
    report = smoke.remote(audio)
    output = BACKEND.parent / ".cache/r2-05"
    output.mkdir(exist_ok=True)
    (output / "smoke.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
