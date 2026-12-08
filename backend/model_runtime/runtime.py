"""Standalone inference and measurements; not an API or survey implementation."""

import base64
import importlib.metadata
import json
import re
import subprocess
import threading
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

from model_runtime.artifacts import check_prepared


class ResourceMonitor:
    """Sample the process tree RSS and whole-device VRAM every 0.5 seconds."""

    def __init__(self):
        import psutil

        self.process = psutil.Process()
        self.psutil = psutil
        self.stop_event = threading.Event()
        self.peak_rss_mib = 0.0
        self.peak_vram_mib = 0.0
        self.gpu = ""
        self.samples = 0
        self.phase = "speechbrain"
        self.phases = {}
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def loop(self):
        while not self.stop_event.is_set():
            rss = 0
            for process in [self.process, *self.process.children(recursive=True)]:
                try:
                    rss += process.memory_info().rss
                except self.psutil.Error:
                    pass
            self.peak_rss_mib = max(self.peak_rss_mib, rss / 1024**2)
            phase = self.phases.setdefault(
                self.phase,
                {"peak_process_tree_rss_mib": 0.0, "peak_device_vram_mib": 0.0},
            )
            phase["peak_process_tree_rss_mib"] = max(
                phase["peak_process_tree_rss_mib"], rss / 1024**2
            )
            result = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.used",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if result.returncode == 0:
                name, used = result.stdout.strip().split(",", 1)
                self.gpu = name.strip()
                self.peak_vram_mib = max(self.peak_vram_mib, float(used))
                phase["peak_device_vram_mib"] = max(
                    phase["peak_device_vram_mib"], float(used)
                )
            self.samples += 1
            self.stop_event.wait(0.5)

    def start(self):
        self.thread.start()

    def finish(self):
        self.stop_event.set()
        self.thread.join(timeout=15)
        result = {
            "gpu": self.gpu,
            "peak_process_tree_rss_mib": round(self.peak_rss_mib, 1),
            "peak_device_vram_mib": self.peak_vram_mib,
            "sample_count": self.samples,
            "sampling_interval_seconds": 0.5,
            "phases": {
                name: {key: round(value, 1) for key, value in data.items()}
                for name, data in self.phases.items()
            },
        }
        peak = Path("/sys/fs/cgroup/memory.peak")
        if peak.exists():
            result["cgroup_memory_peak_mib"] = round(int(peak.read_text()) / 1024**2, 1)
        return result


def test_language_id(fixture):
    started = time.perf_counter()
    import torch
    from speechbrain.inference.classifiers import EncoderClassifier
    from speechbrain.utils.fetching import LocalStrategy

    torch.set_num_threads(4)
    classifier = EncoderClassifier.from_hparams(
        source="/models/voxlingua107",
        savedir="/tmp/voxlingua107",
        overrides={"pretrained_path": "/models/voxlingua107"},
        run_opts={"device": "cpu"},
        # The upstream repo has no optional custom.py. COPY raises on that missing
        # file in SpeechBrain 1.0.3; Linux symlinks keep all real weights local.
        local_strategy=LocalStrategy.SYMLINK,
    )
    load_seconds = time.perf_counter() - started
    devices = sorted({str(param.device) for param in classifier.parameters()})
    if devices != ["cpu"]:
        raise ValueError(f"SpeechBrain must run on CPU; found {devices}")
    classifier.hparams.label_encoder.expect_len(107)
    labels = classifier.hparams.label_encoder.lab2ind
    target_labels = {
        code: [label for label in labels if label.split(":")[0] == code]
        for code in ("en", "zh", "ms", "ta")
    }
    started = time.perf_counter()
    with torch.inference_mode():
        _, log_score, _, predicted = classifier.classify_file(str(fixture))
    latency = time.perf_counter() - started
    result = {
        "success": predicted[0].split(":")[0] == "en" and all(target_labels.values()),
        "label": predicted[0],
        "score": float(log_score.exp().item()),
        "parameter_devices": devices,
        "torch_cuda_build": torch.version.cuda,
        "target_labels_present": target_labels,
        "startup_seconds": round(load_seconds, 3),
        "inference_seconds": round(latency, 3),
    }
    return result, classifier


def server_command():
    return [
        "/opt/llama.cpp/build/bin/llama-server",
        "-m",
        "/models/meralion/meralion-3b-decoder-q4_k_m.gguf",
        "--mmproj",
        "/models/meralion/meralion-3b-mmproj-f16.gguf",
        "--host",
        "127.0.0.1",
        "--port",
        "8090",
        "-ngl",
        "99",
        "--parallel",
        "1",
        "--ctx-size",
        "4096",
        "--threads",
        "4",
    ]


def test_meralion(fixture):
    log_path = Path("/tmp/llama-server.log")
    process = None
    result = {"success": False}
    try:
        started = time.perf_counter()
        with log_path.open("w") as log:
            process = subprocess.Popen(server_command(), stdout=log, stderr=log)
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("llama-server exited before readiness")
            try:
                with urllib.request.urlopen(
                    "http://127.0.0.1:8090/health", timeout=2
                ) as response:
                    if response.status == 200:
                        break
            except (urllib.error.URLError, TimeoutError):
                pass
            time.sleep(0.5)
        else:
            raise TimeoutError("llama-server readiness exceeded 240 seconds")
        result["startup_seconds"] = round(time.perf_counter() - started, 3)
        request = urllib.request.Request(
            "http://127.0.0.1:8090/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            data=json.dumps(
                {
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": (
                                        "Instruction: Please transcribe this speech.\n"
                                        "Follow the text instruction based on "
                                        "the following audio: "
                                    ),
                                },
                                {
                                    "type": "input_audio",
                                    "input_audio": {
                                        "data": base64.b64encode(
                                            fixture.read_bytes()
                                        ).decode("ascii"),
                                        "format": "wav",
                                    },
                                },
                            ],
                        }
                    ],
                    "temperature": 0,
                    "max_tokens": 96,
                    "dry_multiplier": 1.0,
                    "dry_allowed_length": 1,
                }
            ).encode(),
        )
        started = time.perf_counter()
        with urllib.request.urlopen(request, timeout=180) as response:
            result["http_status"] = response.status
            body = json.load(response)
        result["inference_seconds"] = round(time.perf_counter() - started, 3)
        result["output"] = body["choices"][0]["message"]["content"]
        result["timings"] = body.get("timings")
        normalized = re.sub(r"[^a-z]+", " ", result["output"].lower()).strip()
        result["fixture_phrases_present"] = all(
            phrase in normalized
            for phrase in (
                "ask not what your country can do for you",
                "ask what you can do for your country",
            )
        )
    except Exception:
        result["error"] = traceback.format_exc()
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        lines = log_path.read_text(errors="replace").splitlines()
        result["server_log_tail"] = lines[-160:]
        result["cuda_offload_evidence"] = [
            line for line in lines if "offloaded" in line or "CUDA0" in line
        ]
        result["success"] = bool(
            result.get("http_status") == 200
            and result.get("fixture_phrases_present")
            and result["cuda_offload_evidence"]
        )
    return result


def run_smoke():
    entered = time.perf_counter()
    # This alias is needed only by the CPU image linker. Never let the GPU
    # process resolve the stub instead of Modal's injected NVIDIA driver.
    stub_alias = Path("/usr/local/cuda/lib64/stubs/libcuda.so.1")
    if stub_alias.is_symlink():
        stub_alias.unlink()
    pins = check_prepared()
    fixture = Path("/models/fixtures") / pins["fixture"]["name"]
    monitor = ResourceMonitor()
    monitor.start()
    report = {"pins": pins, "success": False, "fixture": pins["fixture"]}
    classifier = None
    try:
        try:
            report["speechbrain"], classifier = test_language_id(fixture)
        except Exception:
            report["speechbrain"] = {
                "success": False,
                "error": traceback.format_exc(),
            }
        # Keep the CPU classifier resident while the GPU model is loaded and tested.
        monitor.phase = "meralion_with_lid_resident"
        report["meralion"] = test_meralion(fixture)
        report["success"] = (
            report["speechbrain"]["success"] and report["meralion"]["success"]
        )
    finally:
        report["resources"] = monitor.finish()
        del classifier
        report["remote_total_seconds"] = round(time.perf_counter() - entered, 3)
        report["installed_packages"] = {
            dist.metadata["Name"]: dist.version
            for dist in importlib.metadata.distributions()
            if dist.metadata["Name"]
        }
        report["llama_build"] = subprocess.run(
            [server_command()[0], "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        ).stderr.strip()
    return report
