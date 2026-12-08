"""R2-03 batch and warm-probe calls in one temporary L4 container lifecycle."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import modal

from modal_app import image as existing_image
from modal_app import weights

app = modal.App("voice-survey-r2-03-benchmark")
image = existing_image.add_local_python_source("benchmarks", "modal_app")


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
class Benchmark:
    @modal.enter()
    def initialize(self):
        from benchmarks.r2_03.engine import Session

        self.session = Session()
        try:
            self.session.start()
        except Exception:
            self.session.close()
            raise

    @modal.method()
    def batch(self, cases, audios, summaries):
        return self.session.batch(cases, audios, summaries)

    @modal.method()
    def warm_probe(self):
        return self.session.probe()

    @modal.method()
    def finish(self):
        return self.session.close()

    @modal.exit()
    def cleanup(self):
        if hasattr(self, "session"):
            self.session.close()


@app.local_entrypoint()
def main():
    from benchmarks.r2_03.engine import model_case

    root = Path.cwd().parent / ".cache/r2-03"
    corpus_bytes = (root / "corpus.json").read_bytes()
    corpus = json.loads(corpus_bytes)
    manifest = json.loads((root / "fixture-manifest.json").read_text())
    by_id = {case["id"]: case for case in corpus["cases"]}
    cases, audios = [], {}
    # Round-robin languages so no single language gets all the earliest calls.
    for index in range(6):
        for language in ("en", "zh", "ms", "ta"):
            case = [item for item in corpus["cases"] if item["language"] == language][
                index
            ]
            cases.append(model_case(case))
    for item in manifest["manifest"]:
        data = (root / "audio" / f"{item['id']}.wav").read_bytes()
        assert hashlib.sha256(data).hexdigest() == item["sha256"]
        audios[item["id"]] = data
    assert len(audios) == len(cases) == len(by_id) == 24
    summaries = [
        {"id": item["id"], "input_answers": item["input_answers"]}
        for item in corpus["summaries"]
    ]
    runner = Benchmark()
    started = time.perf_counter()
    report = {}
    try:
        report = runner.batch.remote(cases, audios, summaries)
        report["cold_first_rpc_wall_seconds"] = round(time.perf_counter() - started, 4)
        before = time.perf_counter()
        probe = runner.warm_probe.remote()
        report["warm_probe_rpc_wall_seconds"] = round(time.perf_counter() - before, 4)
        assert probe["container_identity"] == report["container_identity"]
        report["warm_probe"] = probe
    finally:
        report["final"] = runner.finish.remote()
        report["local_call_lifecycle_seconds"] = round(time.perf_counter() - started, 4)
        report["completed_at_utc"] = datetime.now(UTC).isoformat()
        report["corpus_sha256"] = hashlib.sha256(corpus_bytes).hexdigest()
        (root / "raw-results.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Saved actual outputs and timings: {root / 'raw-results.json'}")
    print(f"Cases: {len(report['cases'])}; summaries: {len(report['summaries'])}")
    print(
        json.dumps(
            {
                key: value
                for key, value in report["final"].items()
                if key != "server_log_tail"
            },
            indent=2,
        )
    )
