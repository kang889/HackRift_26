"""Local authorization prerequisites, frozen sources and regression identity."""

import hashlib
import json
from pathlib import Path


def require_translator_smoke(root):
    path = Path(root) / "translator-smoke.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    cases = result["cases"]
    if len(cases) != 42 or any(
        not row.get("output")
        or (row["language"] != "en" and row.get("http_status") != 200)
        for row in cases
    ):
        raise RuntimeError(
            "CPU Translator smoke must succeed before downloads/GPU work"
        )
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze_sources(backend, root):
    backend, root = Path(backend), Path(root)
    sources = {}
    for name in (
        "schema.py",
        "validation.py",
        "numbers.py",
        "templates.py",
        "fresh.py",
        "runtime.py",
        "translator.py",
    ):
        data = (backend / "benchmarks/r2_03c" / name).read_bytes()
        sources[name] = {
            "sha256": hashlib.sha256(data).hexdigest(),
            "text": data.decode("utf-8"),
        }
    protocol = {"sources": sources, "smoke_sha256": require_translator_smoke(root)}
    (root / "frozen-protocol.json").write_text(
        json.dumps(protocol, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return protocol


def check_frozen(backend, root):
    protocol = json.loads(
        (Path(root) / "frozen-protocol.json").read_text(encoding="utf-8")
    )
    for name, item in protocol["sources"].items():
        if (
            hashlib.sha256(
                (Path(backend) / "benchmarks/r2_03c" / name).read_bytes()
            ).hexdigest()
            != item["sha256"]
        ):
            raise ValueError(
                "Frozen configuration changed; do not tune on evaluation outputs"
            )
    return protocol
