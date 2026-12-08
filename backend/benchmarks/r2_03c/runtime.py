"""Isolated resident Whisper + Qwen comparison; no production adapters."""

import hashlib
import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from benchmarks.r2_03b.modular import ResidentSession
from benchmarks.r2_03b.runtime import device_memory
from benchmarks.r2_03c.schema import SAMPLING, extraction_prompt, extraction_schema
from benchmarks.r2_03c.templates import clarification, summary
from benchmarks.r2_03c.translator import Translator
from benchmarks.r2_03c.validation import validate
from model_runtime.artifacts import verify_file


class HybridSession(ResidentSession):
    def start(self):
        self.hybrid_pins = json.loads(Path("/opt/hybrid-pins.json").read_text())
        manifest = json.loads(Path("/models/r2-03c-manifest.json").read_text())
        if manifest["pins"] != self.hybrid_pins:
            raise ValueError("Hybrid models not prepared at the pinned revisions")
        for model in self.hybrid_pins["models"].values():
            for artifact in model["files"]:
                verify_file(
                    Path("/models") / model["directory"] / artifact["name"],
                    artifact,
                    full=False,
                )
        self.translator = Translator()
        super().start()  # Reuses verified SpeechBrain, Whisper FP16 and 4B Q8.
        self.model_name = "qwen3_4b_instruct_2507_q8"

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
            "model": self.model_name,
            "first_model_query": self.qwen_calls == 0,
            "output": "",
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
                body = json.load(response)
            choice = body["choices"][0]
            result.update(
                output=choice["message"]["content"],
                finish_reason=choice.get("finish_reason"),
                timings=body.get("timings"),
            )
            result["thinking_output_present"] = (
                bool(choice["message"].get("reasoning_content"))
                or "<think>" in result["output"]
            )
        except urllib.error.HTTPError as exc:
            result.update(http_status=exc.code, error="HTTP error; body omitted")
        except (OSError, ValueError, KeyError, IndexError) as exc:
            result.update(http_status=None, error=type(exc).__name__)
        result["seconds"] = round(time.perf_counter() - before, 4)
        return result

    def reference_extractions(self, cases):
        groups = {}
        for case in cases:
            prompt = extraction_prompt(case["expected_answer_en"], case)
            key = hashlib.sha256(prompt.encode()).hexdigest()
            if key not in groups:
                self.monitor.phase = self.model_name + "_reference_extraction"
                result = self.qwen(prompt, extraction_schema(case["fields"]))
                result["validation"] = validate(
                    result["output"], case["fields"], case["expected_answer_en"]
                )
                groups[key] = {
                    "case_ids": [],
                    "input_en": case["expected_answer_en"],
                    "fields": case["fields"],
                    "result": result,
                }
                if result.get("thinking_output_present"):
                    raise RuntimeError(
                        "Thinking was not disabled; stop before evaluation"
                    )
            groups[key]["case_ids"].append(case["id"])
        return groups

    def switch_to_8b(self):
        before_memory = device_memory()
        self.process.terminate()
        self.process.wait(timeout=15)
        self.four_b_offload = [
            line
            for line in self.log_path.read_text(errors="replace").splitlines()
            if "offloaded" in line
        ]
        time.sleep(0.5)
        released_memory = device_memory()
        if released_memory > before_memory - 512:
            raise RuntimeError("4B VRAM was not released; refusing to load 8B")
        model = self.hybrid_pins["models"]["qwen_8b"]
        path = Path("/models") / model["directory"] / model["files"][0]["name"]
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
        self.log_path = Path("/tmp/r2-03c-qwen8.log")
        before = time.perf_counter()
        with self.log_path.open("w") as log:
            self.process = subprocess.Popen(command, stdout=log, stderr=log)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("8B server exited during startup")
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
            raise TimeoutError("8B readiness exceeded 180 seconds")
        self.model_name = "qwen3_8b_q4_k_m"
        return {
            "ready_seconds": round(time.perf_counter() - before, 4),
            "vram_before_release_mib": before_memory,
            "vram_after_4b_release_mib": released_memory,
            "whisper_remained_loaded": self.whisper is not None,
            "command": command,
        }

    def run(self, cohorts, audios, cached_asr):
        before = time.perf_counter()
        all_cases = [case for cases in cohorts.values() for case in cases]
        report = {
            "startup": self.startup,
            "container_identity": self.identity,
            "pins": self.hybrid_pins,
            "sampling": SAMPLING,
            "reference_extraction": {},
            "cohorts": {},
        }
        try:
            report["reference_extraction"]["4b"] = self.reference_extractions(all_cases)
            if hasattr(self, "checkpoint_callback"):
                self.checkpoint_callback(report)
            report["eight_b_startup"] = self.switch_to_8b()
            report["reference_extraction"]["8b"] = self.reference_extractions(all_cases)
            if hasattr(self, "checkpoint_callback"):
                self.checkpoint_callback(report)
            for cohort, cases in cohorts.items():
                rows = []
                report["cohorts"][cohort] = {"cases": rows}
                languages = list(dict.fromkeys(case["language"] for case in cases))
                ordered = []
                for index in range(
                    max(sum(c["language"] == lang for c in cases) for lang in languages)
                ):
                    for language in languages:
                        subset = [c for c in cases if c["language"] == language]
                        if index < len(subset):
                            ordered.append(subset[index])
                for case in ordered:
                    if time.perf_counter() - self.started > 1350:
                        raise TimeoutError(
                            "Conservative experimental time budget exhausted"
                        )
                    self.monitor.phase = "azure_reference_translation"
                    reference_translation = self.translator.translate(
                        case["utterance"], case["language"]
                    )
                    row = {
                        "id": case["id"],
                        "language": case["language"],
                        "azure_reference": reference_translation,
                    }
                    processing_start = time.perf_counter()
                    if cohort == "regression":
                        row["asr"] = {**cached_asr[case["id"]], "cached_r2_03b": True}
                        row["latency_scope"] = (
                            "cached prior ASR; not a fresh full-pipeline timing"
                        )
                    else:
                        data = audios[case["id"]]
                        self.monitor.phase = "fresh_language_id"
                        row["lid"] = self.language_id(data)
                        processing_start = (
                            time.perf_counter()
                        )  # LID is once per confirmed session.
                        self.monitor.phase = "fresh_whisper_asr"
                        row["asr"] = {
                            **self.speech(data, case["language"], "transcribe"),
                            "cached_r2_03b": False,
                        }
                        row["audio_sha256"] = hashlib.sha256(data).hexdigest()
                        row["latency_scope"] = (
                            "fresh serial ASR + Azure + one extraction "
                            "+ validation/templates"
                        )
                    self.monitor.phase = "azure_transcript_translation"
                    row["azure_transcript"] = self.translator.translate(
                        row["asr"]["output"], case["language"]
                    )
                    self.monitor.phase = "qwen8_pipeline_extraction"
                    text = row["azure_transcript"]["output"]
                    if text:
                        row["extraction"] = self.qwen(
                            extraction_prompt(text, case),
                            extraction_schema(case["fields"]),
                        )
                    else:
                        row["extraction"] = {
                            "http_status": None,
                            "output": "",
                            "error": "Translation failed; extraction not attempted",
                            "seconds": 0.0,
                        }
                    validation_start = time.perf_counter()
                    row["validation"] = validate(
                        row["extraction"]["output"], case["fields"], text
                    )
                    row["validation_seconds"] = round(
                        time.perf_counter() - validation_start, 6
                    )
                    row["clarification"] = clarification(
                        row["validation"], case["language"]
                    )
                    row["after_one_clarification"] = clarification(
                        row["validation"], case["language"], previous_clarifications=1
                    )
                    row["summary"] = summary(row["validation"])
                    row["processing_seconds"] = round(
                        time.perf_counter() - processing_start, 4
                    )
                    rows.append(row)
                    if hasattr(self, "checkpoint_callback"):
                        self.checkpoint_callback(report)
                    print(
                        f"Hybrid {cohort}: {case['id']} "
                        f"status={row['validation']['status']}",
                        flush=True,
                    )
                report["cohorts"][cohort] = {
                    "cases": rows,
                    "resource_snapshot": self.resource_snapshot(),
                }
            report["probe_before_close"] = self.probe()
        finally:
            report["final"] = self.close()
            report["batch_seconds"] = round(time.perf_counter() - before, 4)
        return report
