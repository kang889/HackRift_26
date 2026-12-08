"""Transient, sequential speech-only comparison on one L4; no API features."""

import gc
import hashlib
import importlib.metadata
import io
import json
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from benchmarks.r2_03.engine import Session
from model_runtime.artifacts import verify_file
from model_runtime.runtime import ResourceMonitor, server_command

ORDER = ["meralion_3b_q4", "meralion_3b_q8", "meralion_10b_q8"]
PROMPTS = {
    "transcription": "Please transcribe this speech.",
    "translation": "Please translate the speech into English",
}


def pinned_models():
    pins = json.loads(Path("/opt/comparison-pins.json").read_text())
    manifest = json.loads(Path("/models/r2-03b-manifest.json").read_text())
    if manifest["pins"] != pins:
        raise ValueError("Comparison weights are not prepared at the pinned revisions")
    for model in pins["models"].values():
        for artifact in model["files"]:
            verify_file(
                Path("/models") / model["directory"] / artifact["name"],
                artifact,
                full=False,
            )
    return pins


def device_memory():
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    return float(result.stdout.strip())


class SpeechSession(Session):
    def start(self, model, decoder):
        self.started = time.perf_counter()
        self.identity = str(uuid.uuid4())
        self.process = None
        self.closed = False
        self.monitor = ResourceMonitor()
        self.monitor.phase = "initialization"
        self.monitor.start()
        self.call_index = 0
        stub = Path("/usr/local/cuda/lib64/stubs/libcuda.so.1")
        if stub.is_symlink():
            stub.unlink()
        directory = Path("/models") / model["directory"]
        command = server_command()
        command[command.index("-m") + 1] = str(directory / decoder)
        projector = next(x["name"] for x in model["files"] if "mmproj" in x["name"])
        command[command.index("--mmproj") + 1] = str(directory / projector)
        self.log_path = Path("/tmp") / f"comparison-{self.identity}.log"
        with self.log_path.open("w") as log:
            self.process = subprocess.Popen(command, stdout=log, stderr=log)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("llama-server exited during startup")
            try:
                with urllib.request.urlopen(
                    "http://127.0.0.1:8090/health", timeout=2
                ) as response:
                    if response.status == 200:
                        break
            except (urllib.error.URLError, TimeoutError):
                pass
            time.sleep(0.25)
        else:
            raise TimeoutError("llama-server readiness exceeded 180 seconds")
        self.startup = {
            "container_identity": self.identity,
            "server_command": command,
            "ready_seconds": round(time.perf_counter() - self.started, 4),
        }


def meralion_comparison(cases, audios):
    pins = pinned_models()
    result = {"pins": pins, "models": [], "model_order": ORDER}
    deadline = time.monotonic() + 840
    for name in ORDER:
        if time.monotonic() > deadline - 200:
            raise TimeoutError("Conservative experimental time budget exhausted")
        group = "meralion_10b" if "10b" in name else "meralion_3b"
        model = pins["models"][group]
        suffix = "q4_k_m.gguf" if name.endswith("q4") else "q8_0.gguf"
        decoder = next(x["name"] for x in model["files"] if x["name"].endswith(suffix))
        session = SpeechSession()
        record = {"name": name, "cases": [], "vram_before_mib": device_memory()}
        try:
            session.start(model, decoder)
            record["startup"] = session.startup
            for case in cases:
                if time.monotonic() > deadline:
                    raise TimeoutError(
                        "Conservative experimental time budget exhausted"
                    )
                audio = audios[case["id"]]
                row = {
                    "id": case["id"],
                    "language": case["language"],
                    "audio_sha256": hashlib.sha256(audio).hexdigest(),
                }
                for task, prompt in PROMPTS.items():
                    session.monitor.phase = task
                    row[task] = session.chat(prompt, audio, 256)
                record["cases"].append(row)
                print(f"{name}: {case['id']} completed", flush=True)
        finally:
            record["final"] = session.close()
            # The model lives in a child process. wait() in close releases its CUDA
            # context; verify memory returns before another server is launched.
            for _ in range(20):
                if device_memory() <= record["vram_before_mib"] + 128:
                    break
                time.sleep(0.25)
            record["vram_after_release_mib"] = device_memory()
            if record["vram_after_release_mib"] > record["vram_before_mib"] + 128:
                raise RuntimeError("VRAM not released; refusing to start another model")
            result["models"].append(record)
    return result


def whisper_comparison(cases, audios):
    from faster_whisper import WhisperModel

    pins = pinned_models()
    monitor = ResourceMonitor()
    monitor.phase = "initialization"
    monitor.start()
    started = time.perf_counter()
    model = None
    record = {"name": "whisper_large_v3_fp16", "cases": []}
    try:
        directory = Path("/models") / pins["models"]["whisper_large_v3"]["directory"]
        model = WhisperModel(
            str(directory),
            device="cuda",
            compute_type="float16",
            cpu_threads=4,
            num_workers=1,
            local_files_only=True,
        )
        record["startup"] = {"ready_seconds": round(time.perf_counter() - started, 4)}
        record["dependencies"] = {
            name: importlib.metadata.version(name)
            for name in ("faster-whisper", "ctranslate2", "nvidia-cudnn-cu12")
        }
        record["settings"] = {
            "compute_type": "float16",
            "beam_size": 5,
            "language": "known source language supplied",
            "vad_filter": False,
            "temperature": [0, 0.2, 0.4, 0.6, 0.8, 1.0],
            "initial_prompt": None,
            "hotwords": None,
            "other_options": "faster-whisper 1.2.1 defaults",
        }
        for index, case in enumerate(cases):
            audio = audios[case["id"]]
            row = {
                "id": case["id"],
                "language": case["language"],
                "audio_sha256": hashlib.sha256(audio).hexdigest(),
            }
            for task in PROMPTS:
                monitor.phase = task
                before = time.perf_counter()
                segments, info = model.transcribe(
                    io.BytesIO(audio),
                    language=case["language"],
                    task="transcribe" if task == "transcription" else "translate",
                    beam_size=5,
                    vad_filter=False,
                )
                segments = list(segments)  # Force generator inference inside timing.
                row[task] = {
                    "output": " ".join(segment.text.strip() for segment in segments),
                    "seconds": round(time.perf_counter() - before, 4),
                    "success": True,
                    "first_model_query": index == 0 and task == "transcription",
                    "language": info.language,
                    "segments": [segment._asdict() for segment in segments],
                }
            record["cases"].append(row)
            print(f"whisper_large_v3_fp16: {case['id']} completed", flush=True)
    finally:
        if model is not None:
            model.model.unload_model()
            del model
            gc.collect()
        record["final"] = {
            "resources": monitor.finish(),
            "session_lifetime_seconds": round(time.perf_counter() - started, 4),
            "vram_after_unload_mib": device_memory(),
        }
    return {"pins": pins, "models": [record]}
