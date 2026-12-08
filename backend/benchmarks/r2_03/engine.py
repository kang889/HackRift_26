"""One-container benchmark session; no application endpoints or adapters."""

import base64
import hashlib
import io
import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

from model_runtime.artifacts import check_prepared
from model_runtime.runtime import ResourceMonitor, server_command, test_language_id


def model_case(case):
    """Explicit allowlist: never send references, expected values or TTS text."""
    return {
        key: case[key]
        for key in ("id", "language", "question", "completeness_rule", "fields")
    }


def extraction_instruction(case):
    return (
        "Record a fictional patient's questionnaire answer from the audio only. "
        "Do not diagnose, advise treatment, infer conditions or invent facts. "
        f"Confirmed language: {case['language']}. Question: {case['question']} "
        f"Completeness rule: {case['completeness_rule']} "
        "Explicit unknown/uncertain information is valid; do not call it vague "
        "merely because it is short. Return only one JSON object with keys: "
        "answer_en (concise English preserving negation and uncertainty), "
        "status (ok, vague, unclear or declined), value (object with exactly "
        f"these fields: {', '.join(case['fields'])}), follow_up_text. "
        "Value fields use English; use null for details not provided and 'unknown' "
        "only when the patient explicitly does not know. For vague answers, ask "
        "ONE short relevant neutral clarification in the confirmed language, "
        "without suggesting an answer, drug or dose; otherwise follow_up_text "
        "must be null. Do not add code fences or other text."
    )


class Session:
    def start(self):
        self.started = time.perf_counter()
        self.identity = f"{socket.gethostname()}:{os.getpid()}"
        self.process = None
        self.closed = False
        self.monitor = ResourceMonitor()
        self.monitor.phase = "cold_initialization"
        self.monitor.start()
        stub = Path("/usr/local/cuda/lib64/stubs/libcuda.so.1")
        if stub.is_symlink():
            stub.unlink()
        self.pins = check_prepared()
        control, self.classifier = test_language_id(
            Path("/models/fixtures") / self.pins["fixture"]["name"]
        )
        self.log_path = Path("/tmp/r2-03-llama.log")
        started = time.perf_counter()
        with self.log_path.open("w") as log:
            self.process = subprocess.Popen(server_command(), stdout=log, stderr=log)
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("llama-server exited during benchmark startup")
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
            raise TimeoutError("llama-server readiness exceeded 240 seconds")
        self.startup = {
            "container_identity": self.identity,
            "speechbrain_load_seconds": control["startup_seconds"],
            "real_jfk_control_lid": control,
            "llama_ready_seconds": round(time.perf_counter() - started, 4),
            "total_initialization_seconds": round(
                time.perf_counter() - self.started, 4
            ),
        }
        self.call_index = 0

    def chat(self, instruction, audio=None, max_tokens=160):
        if audio is None:
            content = instruction
        else:
            content = [
                {
                    "type": "text",
                    "text": "Instruction: "
                    + instruction
                    + "\nFollow the text instruction based on the following audio: ",
                },
                {
                    "type": "input_audio",
                    "input_audio": {
                        "data": base64.b64encode(audio).decode("ascii"),
                        "format": "wav",
                    },
                },
            ]
        payload = {
            "messages": [{"role": "user", "content": content}],
            "temperature": 0,
            "max_tokens": max_tokens,
            "dry_multiplier": 1.0,
            "dry_allowed_length": 1,
            "cache_prompt": False,
        }
        started = time.perf_counter()
        result = {
            "request_index": self.call_index,
            "first_model_query": self.call_index == 0,
        }
        self.call_index += 1
        try:
            request = urllib.request.Request(
                "http://127.0.0.1:8090/v1/chat/completions",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                result["http_status"] = response.status
                body = json.load(response)
            result["output"] = body["choices"][0]["message"]["content"]
            result["finish_reason"] = body["choices"][0].get("finish_reason")
            result["timings"] = body.get("timings")
        except urllib.error.HTTPError as exc:
            result.update(http_status=exc.code, error="HTTP failure; body omitted")
        except (OSError, ValueError, KeyError, IndexError) as exc:
            result.update(http_status=None, error=type(exc).__name__)
        result["seconds"] = round(time.perf_counter() - started, 4)
        return result

    def batch(self, cases, audios, summaries):
        import numpy as np
        import torch

        started = time.perf_counter()
        results = []
        for case in cases:
            audio = audios[case["id"]]
            with wave.open(io.BytesIO(audio), "rb") as wav:
                assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (
                    16000,
                    1,
                    2,
                )
                duration = wav.getnframes() / 16000
                # Language detection uses only the initial five seconds, as in BUILD.
                pcm = wav.readframes(min(wav.getnframes(), 5 * 16000))
            signal = torch.from_numpy(
                np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768
            ).unsqueeze(0)
            self.monitor.phase = "language_id"
            before = time.perf_counter()
            with torch.inference_mode():
                _, score, _, predicted = self.classifier.classify_batch(signal)
            row = {
                "id": case["id"],
                "audio_sha256": hashlib.sha256(audio).hexdigest(),
                "duration_seconds": round(duration, 4),
                "lid": {
                    "label": predicted[0],
                    "score": float(score.exp().item()),
                    "seconds": round(time.perf_counter() - before, 4),
                    "audio_seconds_used": min(5, duration),
                },
            }
            self.monitor.phase = "transcription"
            row["transcription"] = self.chat(
                "Please transcribe this speech in its original language.", audio, 128
            )
            self.monitor.phase = "translation"
            row["translation"] = self.chat(
                "Please translate this speech into English. Preserve medicine names, "
                "doses, negation and uncertainty. Do not add facts.",
                audio,
                128,
            )
            self.monitor.phase = "extraction"
            row["extraction"] = self.chat(extraction_instruction(case), audio, 220)
            results.append(row)
            print(
                f"Benchmarked {case['id']}: "
                + ", ".join(
                    f"{task}={row[task]['http_status']}"
                    for task in ("transcription", "translation", "extraction")
                ),
                flush=True,
            )
        self.monitor.phase = "summary_text_only"
        summary_results = []
        for case in summaries:
            instruction = (
                "Summarize only these fictional patient-reported answers "
                "in concise English. Preserve every medical fact, negation and "
                "uncertainty; distinguish missing details from explicit unknowns. "
                "Do not infer diagnoses, recommend treatment "
                "or invent medicine names/doses. Output only the summary.\nAnswers: "
                + json.dumps(case["input_answers"])
            )
            summary_results.append(
                {"id": case["id"], **self.chat(instruction, max_tokens=160)}
            )
            print(f"Summary tested: {case['id']}", flush=True)
        return {
            "startup": self.startup,
            "cases": results,
            "summaries": summary_results,
            "pins": self.pins,
            "batch_seconds": round(time.perf_counter() - started, 4),
            "container_identity": self.identity,
        }

    def probe(self):
        started = time.perf_counter()
        with urllib.request.urlopen(
            "http://127.0.0.1:8090/health", timeout=3
        ) as response:
            status = response.status
        return {
            "container_identity": self.identity,
            "http_status": status,
            "server_ready_probe_seconds": round(time.perf_counter() - started, 5),
        }

    def close(self):
        if self.closed:
            return self.final_metrics
        self.closed = True
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self.final_metrics = {
            "resources": self.monitor.finish(),
            "session_lifetime_seconds": round(time.perf_counter() - self.started, 4),
            "container_identity": self.identity,
        }
        if hasattr(self, "log_path") and self.log_path.exists():
            lines = self.log_path.read_text(errors="replace").splitlines()
            self.final_metrics["server_log_tail"] = lines[-120:]
            self.final_metrics["cuda_offload_evidence"] = [
                line for line in lines if "offloaded" in line or "CLIP using" in line
            ]
        return self.final_metrics
