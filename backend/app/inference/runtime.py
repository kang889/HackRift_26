"""Explicit local lifecycle for the existing cached Whisper/Qwen4B pair; no deploy."""

import http.client
import json
import os
import subprocess
import time
from pathlib import Path

from app.inference.pipeline import ProvisionalInferenceService
from app.inference.qwen import LlamaChatClient, QwenInterpretationAdapter
from app.inference.translator import AzureTranslatorAdapter
from app.inference.types import DEFAULT_QWEN_MODEL, InferenceFailure
from app.inference.whisper import WhisperAdapter, WhisperProcess
from model_runtime.artifacts import verify_file


class CachedInferenceRuntime:
    """Caller owns one lifecycle. Nothing starts at import or per-answer creation."""

    def __init__(
        self,
        model_root="/models",
        *,
        pins_path=None,
        model_id=DEFAULT_QWEN_MODEL,
        qwen_key="qwen_4b",
        binary="/opt/llama.cpp/build/bin/llama-server",
        port=8090,
        startup_timeout=120,
    ):
        self.model_root = Path(model_root)
        self.pins_path = (
            Path(pins_path)
            if pins_path
            else (
                Path(__file__).resolve().parents[2]
                / "benchmarks/r2_03b/modular-pins.json"
            )
        )
        self.model_id, self.qwen_key, self.binary = model_id, qwen_key, binary
        self.port, self.startup_timeout = port, startup_timeout
        self.whisper_engine = self.qwen_process = None
        self.service = None
        self.startup_metadata = {}

    def _cached_models(self):
        try:
            pins = json.loads(self.pins_path.read_text(encoding="utf-8"))
            manifest = json.loads(
                (self.model_root / "r2-03b-modular-manifest.json").read_text()
            )
            if manifest["pins"] != pins:
                raise ValueError("Different cached model revisions")
            selected = {}
            for key in ("whisper_large_v3", self.qwen_key):
                model = pins["models"][key]
                directory = self.model_root / model["directory"]
                for artifact in model["files"]:
                    verify_file(directory / artifact["name"], artifact, full=False)
                selected[key] = (model, directory)
            return selected
        except (OSError, KeyError, ValueError):
            raise InferenceFailure(
                "runtime", "verified_cached_models_required"
            ) from None

    def start(self):
        if self.service is not None or self.whisper_engine is not None:
            raise InferenceFailure("runtime", "runtime_already_started")
        before = time.perf_counter()
        cached = self._cached_models()
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["HF_DATASETS_OFFLINE"] = "1"
        # Reuse the previous successful CUDA runtime's driver-shadowing fix.
        stub = Path("/usr/local/cuda/lib64/stubs/libcuda.so.1")
        if stub.is_symlink():
            stub.unlink()
        whisper, whisper_path = cached["whisper_large_v3"]
        qwen, qwen_path = cached[self.qwen_key]
        try:
            self.whisper_engine = WhisperProcess(
                whisper_path, startup_timeout=self.startup_timeout
            )
            self.whisper_engine.start()
            gguf = next(
                item["name"] for item in qwen["files"] if item["name"].endswith(".gguf")
            )
            command = [
                self.binary,
                "-m",
                str(qwen_path / gguf),
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
                "--alias",
                self.model_id,
                "-ngl",
                "99",
                "--parallel",
                "1",
                "--ctx-size",
                "4096",
                "--threads",
                "4",
                "--jinja",
            ]
            # Do not put patient prompt/output text in subprocess logs.
            self.qwen_process = subprocess.Popen(
                command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            deadline = time.monotonic() + self.startup_timeout
            while time.monotonic() < deadline:
                if self.qwen_process.poll() is not None:
                    raise InferenceFailure("runtime", "qwen_startup_failed")
                connection = http.client.HTTPConnection(
                    "127.0.0.1", self.port, timeout=1
                )
                try:
                    connection.request("GET", "/health")
                    if connection.getresponse().status == 200:
                        break
                except OSError:
                    pass
                finally:
                    connection.close()
                time.sleep(0.1)
            else:
                raise InferenceFailure("runtime", "qwen_startup_timeout")
            self.service = ProvisionalInferenceService(
                WhisperAdapter(self.whisper_engine, revision=whisper["revision"]),
                AzureTranslatorAdapter(),
                QwenInterpretationAdapter(
                    LlamaChatClient(
                        f"http://127.0.0.1:{self.port}", on_timeout=self.stop_qwen
                    ),
                    model_id=self.model_id,
                ),
            )
            self.startup_metadata = {
                "seconds": time.perf_counter() - before,
                "whisper_revision": whisper["revision"],
                "qwen_revision": qwen["revision"],
                "qwen_model_id": self.model_id,
                "whisper_compute_type": "float16",
            }
            return self
        except Exception:
            self.close()
            raise

    def healthy(self):
        """Input: none | Action: probe owned processes | Output: True if both alive.

        A worker-level timeout deliberately kills Whisper or llama-server; the
        caller then restarts explicitly instead of reusing a dead runtime.
        """
        whisper = self.whisper_engine
        return bool(
            self.service is not None
            and whisper is not None
            and whisper.process is not None
            and whisper.process.is_alive()
            and self.qwen_process is not None
            and self.qwen_process.poll() is None
        )

    def restart(self):
        """Input: none | Action: close then start | Output: this runtime."""
        self.close()
        return self.start()

    def stop_qwen(self):
        if self.qwen_process is not None:
            if self.qwen_process.poll() is None:
                self.qwen_process.terminate()
                try:
                    self.qwen_process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.qwen_process.kill()
                    self.qwen_process.wait(timeout=3)
            self.qwen_process = None

    def close(self):
        try:
            self.stop_qwen()
        finally:
            if self.whisper_engine is not None:
                self.whisper_engine.close()
                self.whisper_engine = None
            self.service = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *_):
        self.close()
