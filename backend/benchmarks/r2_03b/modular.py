"""Stage-isolated benchmark with resident CPU LID and GPU Whisper + Qwen."""

import hashlib
import importlib.metadata
import io
import json
import subprocess
import time
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path

from benchmarks.r2_03b.prompts import (
    CLARIFICATION_SCHEMA,
    SAMPLING,
    clarify,
    extract,
    extraction_schema,
    summarize,
    translate,
)
from benchmarks.r2_03b.validation import validate, validate_clarification
from model_runtime.artifacts import check_prepared, verify_file
from model_runtime.runtime import ResourceMonitor, test_language_id


class ResidentSession:
    def __init__(self):
        self.closed = False
        self.monitor = None
        self.whisper = None
        self.process = None
        self.started = time.perf_counter()
        self.identity = str(uuid.uuid4())
        self.qwen_calls = 0
        self.whisper_calls = 0
        self.log_path = Path("/tmp/r2-03b-qwen.log")

    def start(self):
        from faster_whisper import WhisperModel

        self.monitor = ResourceMonitor()
        self.monitor.phase = "cold_start"
        self.monitor.start()
        self.pins = json.loads(Path("/opt/modular-pins.json").read_text())
        manifest = json.loads(Path("/models/r2-03b-modular-manifest.json").read_text())
        if manifest["pins"] != self.pins:
            raise ValueError("Cached model manifest does not match pinned revisions")
        for model in self.pins["models"].values():
            for artifact in model["files"]:
                verify_file(
                    Path("/models") / model["directory"] / artifact["name"],
                    artifact,
                    full=False,
                )
        baseline_pins = check_prepared()
        control, self.classifier = test_language_id(
            Path("/models/fixtures") / baseline_pins["fixture"]["name"]
        )
        before = time.perf_counter()
        directory = (
            Path("/models") / self.pins["models"]["whisper_large_v3"]["directory"]
        )
        self.whisper = WhisperModel(
            str(directory),
            device="cuda",
            compute_type="float16",
            cpu_threads=4,
            num_workers=1,
            local_files_only=True,
        )
        whisper_seconds = time.perf_counter() - before
        # A link-time CUDA stub alias from the cached builder must never shadow
        # the injected real device driver in this inference container.
        stub = Path("/usr/local/cuda/lib64/stubs/libcuda.so.1")
        if stub.is_symlink():
            stub.unlink()
        qwen = self.pins["models"]["qwen_4b"]
        path = Path("/models") / qwen["directory"] / qwen["files"][0]["name"]
        command = [
            "/opt/llama.cpp/build/bin/llama-server",
            "-m",
            str(path),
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
            "--jinja",
        ]
        before = time.perf_counter()
        with self.log_path.open("w") as log:
            self.process = subprocess.Popen(command, stdout=log, stderr=log)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("Qwen server exited during initialization")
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
            raise TimeoutError("Qwen startup exceeded 180 seconds")
        self.startup = {
            "container_identity": self.identity,
            "speechbrain_control": control,
            "whisper_load_seconds": round(whisper_seconds, 4),
            "qwen_ready_seconds": round(time.perf_counter() - before, 4),
            "total_initialization_seconds": round(
                time.perf_counter() - self.started, 4
            ),
            "qwen_command": command,
            "whisper_compute_type": getattr(
                self.whisper.model, "compute_type", "float16 requested"
            ),
            "dependencies": {
                package: importlib.metadata.version(package)
                for package in (
                    "faster-whisper",
                    "ctranslate2",
                    "speechbrain",
                    "torch",
                    "nvidia-cublas-cu12",
                    "nvidia-cudnn-cu12",
                    "huggingface-hub",
                )
            },
        }
        print("SpeechBrain CPU, Whisper FP16 and Qwen Q8 all ready", flush=True)

    def qwen(self, instruction, schema=None, max_tokens=512):
        payload = {
            "messages": [{"role": "user", "content": instruction}],
            "max_tokens": max_tokens,
            **SAMPLING,
        }
        if schema is not None:
            payload["response_format"] = {"type": "json_object", "schema": schema}
        before = time.perf_counter()
        result = {
            "request_index": self.qwen_calls,
            "first_model_query": self.qwen_calls == 0,
        }
        self.qwen_calls += 1
        try:
            request = urllib.request.Request(
                "http://127.0.0.1:8090/v1/chat/completions",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                result["http_status"] = response.status
                data = json.load(response)
            result.update(
                output=data["choices"][0]["message"]["content"],
                finish_reason=data["choices"][0].get("finish_reason"),
                timings=data.get("timings"),
            )
        except urllib.error.HTTPError as exc:
            result.update(
                http_status=exc.code, error="HTTP error; body omitted", output=""
            )
        except (OSError, ValueError, KeyError, IndexError) as exc:
            result.update(http_status=None, error=type(exc).__name__, output="")
        result["seconds"] = round(time.perf_counter() - before, 4)
        return result

    def speech(self, data, language, task):
        before = time.perf_counter()
        result = {
            "request_index": self.whisper_calls,
            "first_model_query": self.whisper_calls == 0,
        }
        self.whisper_calls += 1
        try:
            segments, info = self.whisper.transcribe(
                io.BytesIO(data),
                language=language,
                task=task,
                beam_size=5,
                vad_filter=False,
            )
            segments = list(segments)
            result.update(
                output=" ".join(segment.text.strip() for segment in segments),
                success=True,
                language=info.language,
                segments=[segment._asdict() for segment in segments],
            )
        except (OSError, ValueError, RuntimeError) as exc:
            result.update(success=False, error=type(exc).__name__, output="")
        result["seconds"] = round(time.perf_counter() - before, 4)
        return result

    def language_id(self, data):
        import numpy as np
        import torch

        with wave.open(io.BytesIO(data), "rb") as audio:
            duration = audio.getnframes() / 16000
            pcm = audio.readframes(min(audio.getnframes(), 5 * 16000))
        signal = torch.from_numpy(
            np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768
        ).unsqueeze(0)
        before = time.perf_counter()
        with torch.inference_mode():
            _, score, _, label = self.classifier.classify_batch(signal)
        return {
            "label": label[0],
            "score": float(score.exp().item()),
            "seconds": round(time.perf_counter() - before, 4),
            "audio_seconds_used": min(5, duration),
        }

    def batch(self, cases, audios):
        started = time.perf_counter()
        rows = []
        for case in cases:
            if time.perf_counter() - self.started > 1650:
                raise TimeoutError("Conservative GPU time budget exhausted")
            data = audios[case["id"]]
            row = {
                "id": case["id"],
                "language": case["language"],
                "audio_sha256": hashlib.sha256(data).hexdigest(),
            }
            self.monitor.phase = "language_id"
            row["lid"] = self.language_id(data)
            self.monitor.phase = "A_transcription"
            row["A"] = self.speech(data, case["language"], "transcribe")
            self.monitor.phase = "B_direct_translation"
            row["B"] = self.speech(data, case["language"], "translate")
            self.monitor.phase = "C_reference_translation"
            row["C"] = self.qwen(
                translate(case["utterance"], case["language"]), max_tokens=256
            )
            self.monitor.phase = "D_transcript_translation"
            row["D"] = self.qwen(
                translate(row["A"]["output"], case["language"]), max_tokens=256
            )
            self.monitor.phase = "E_reference_extraction"
            schema = extraction_schema(case["fields"])
            row["E"] = self.qwen(extract(case["expected_answer_en"], case), schema)
            row["E"]["validation"] = validate(
                row["E"]["output"], case["fields"], case["expected_answer_en"]
            )
            self.monitor.phase = "F_pipeline_extraction"
            row["F"] = self.qwen(extract(row["D"]["output"], case), schema)
            row["F"]["validation"] = validate(
                row["F"]["output"], case["fields"], row["D"]["output"]
            )
            self.monitor.phase = "G_reference_clarification"
            row["G_reference"] = self.qwen(
                clarify(case["expected_answer_en"], case), CLARIFICATION_SCHEMA, 160
            )
            row["G_reference"]["validation"] = validate_clarification(
                row["G_reference"]["output"]
            )
            self.monitor.phase = "G_pipeline_clarification"
            row["G"] = self.qwen(
                clarify(row["D"]["output"], case), CLARIFICATION_SCHEMA, 160
            )
            row["G"]["validation"] = validate_clarification(row["G"]["output"])
            row["measured_core_component_sum_seconds"] = round(
                sum(row[stage]["seconds"] for stage in ("A", "D", "F")), 4
            )
            row["measured_with_clarification_component_sum_seconds"] = round(
                row["measured_core_component_sum_seconds"] + row["G"]["seconds"], 4
            )
            rows.append(row)
            print(f"Completed stages A-G: {case['id']}", flush=True)
        self.monitor.phase = "H_summaries"
        summaries = []
        by_id = {row["id"]: row for row in rows}
        for language in dict.fromkeys(case["language"] for case in cases):
            subset = [case for case in cases if case["language"] == language]
            for categories in (
                ("symptom", "medication", "allergy"),
                ("negation",),
                ("uncertainty",),
                ("vague",),
            ):
                members = [case for case in subset if case["category"] in categories]
                answers = []
                for case in members:
                    row = by_id[case["id"]]
                    valid = row["F"]["validation"]
                    answer = {"question": case["question"], "status": valid["status"]}
                    if valid["accepted"]:
                        answer.update(
                            answer_en=row["D"]["output"], fields=valid["fields"]
                        )
                    else:
                        answer["validation"] = (
                            "Rejected; patient answer remains unresolved"
                        )
                    answers.append(answer)
                summaries.append(
                    {
                        "id": f"{language}_{'_'.join(categories)}",
                        "language": language,
                        "case_ids": [case["id"] for case in members],
                        "input_answers": answers,
                        **self.qwen(summarize(answers), max_tokens=256),
                    }
                )
        return {
            "startup": self.startup,
            "container_identity": self.identity,
            "cases": rows,
            "summaries": summaries,
            "pins": self.pins,
            "batch_seconds": round(time.perf_counter() - started, 4),
            "settings": {
                "qwen_sampling": SAMPLING,
                "whisper_beam_size": 5,
                "whisper_other_parameters": "faster-whisper 1.2.1 defaults",
                "known_language_supplied_to_whisper": True,
            },
        }

    def probe(self):
        before = time.perf_counter()
        with urllib.request.urlopen(
            "http://127.0.0.1:8090/health", timeout=3
        ) as response:
            status = response.status
        return {
            "container_identity": self.identity,
            "http_status": status,
            "whisper_still_loaded": self.whisper is not None,
            "qwen_requests": self.qwen_calls,
            "whisper_requests": self.whisper_calls,
            "seconds": round(time.perf_counter() - before, 5),
        }

    def resource_snapshot(self):
        """Retain inference telemetry before returning a potentially large result."""
        return {
            "container_identity": self.identity,
            "peak_process_tree_rss_mib": round(self.monitor.peak_rss_mib, 1),
            "peak_device_vram_mib": self.monitor.peak_vram_mib,
            "sample_count": self.monitor.samples,
            "phases": {
                name: values.copy()
                for name, values in self.monitor.phases.copy().items()
            },
        }

    def profile(self, cases, audios):
        """Instrumentation-only replay; never merged into quality scores."""
        rows = []
        try:
            for case in cases:
                data = audios[case["id"]]
                row = {"id": case["id"]}
                self.monitor.phase = "profile_language_id"
                row["lid"] = self.language_id(data)
                self.monitor.phase = "profile_whisper_transcription"
                row["A"] = self.speech(data, case["language"], "transcribe")
                self.monitor.phase = "profile_whisper_direct_translation"
                row["B"] = self.speech(data, case["language"], "translate")
                self.monitor.phase = "profile_qwen_translation"
                row["D"] = self.qwen(
                    translate(row["A"]["output"], case["language"]), max_tokens=256
                )
                self.monitor.phase = "profile_qwen_extraction"
                row["F"] = self.qwen(
                    extract(row["D"]["output"], case), extraction_schema(case["fields"])
                )
                rows.append(row)
            self.monitor.phase = "profile_summary"
            # Independent fictional respondents; summarize each separately.
            summaries = [
                self.qwen(
                    summarize([{"answer_en": row["D"]["output"]}]), max_tokens=256
                )
                for row in rows
            ]
            probe = self.probe()
        finally:
            metrics = self.close()  # Capture the SAME inference session, no later RPC.
        return {
            "startup": self.startup,
            "cases": rows,
            "summaries": summaries,
            "probe_before_close": probe,
            "final": metrics,
            "quality_scored": False,
            "scope": "Longest cached clip per language; resource instrumentation only",
        }

    def close(self):
        if self.closed:
            return self.final
        self.closed = True
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        if self.whisper is not None:
            self.whisper.model.unload_model()
            self.whisper = None
        self.final = {
            "container_identity": self.identity,
            "resources": self.monitor.finish() if self.monitor else {},
            "session_lifetime_seconds": round(time.perf_counter() - self.started, 4),
        }
        if self.log_path.exists():
            lines = self.log_path.read_text(errors="replace").splitlines()
            self.final["cuda_offload_evidence"] = [
                line for line in lines if "offloaded" in line
            ]
            self.final["server_log_tail"] = lines[-50:]
        return self.final
