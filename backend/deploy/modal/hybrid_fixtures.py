"""CPU-only fresh fixture synthesis after freezing the experimental configuration."""

import json
from pathlib import Path

import modal

app = modal.App("voice-survey-r2-03c-fixtures")
image = modal.Image.debian_slim(python_version="3.11").add_local_python_source(
    "benchmarks"
)
volume = modal.Volume.from_name("voice-survey-models")


@app.function(
    image=image,
    gpu=None,
    cpu=0.125,
    memory=256,
    volumes={"/models": volume},
    secrets=[
        modal.Secret.from_name(
            "azure-speech", required_keys=["SPEECH_KEY", "SPEECH_REGION"]
        )
    ],
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=600,
    retries=0,
)
def generate(cases):
    import hashlib

    from benchmarks.r2_03.fixtures import synthesize

    directory = Path("/models/benchmark-fixtures/r2-03c")
    directory.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(
        json.dumps(cases, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()
    metadata = directory / "manifest.json"
    if metadata.exists():
        previous = json.loads(metadata.read_text())
        if previous["corpus_sha256"] != identity:
            raise ValueError("Cloud fixture cache has different references")
        result = previous["result"]
        audio = {}
        for item in result["manifest"]:
            data = (directory / f"{item['id']}.wav").read_bytes()
            if hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError("Cloud fixture cache checksum failed")
            audio[item["id"]] = data
        return {**result, "audio": audio}
    result = synthesize(cases)
    for name, data in result["audio"].items():
        (directory / f"{name}.wav").write_bytes(data)
    metadata.write_text(
        json.dumps(
            {"corpus_sha256": identity, "result": {"manifest": result["manifest"]}},
            indent=2,
        )
    )
    volume.commit()
    return result


@app.local_entrypoint()
def main(budget_usd: float = 0):
    from benchmarks.r2_03b.fixtures import load_verified
    from benchmarks.r2_03c.fresh import build_fresh
    from benchmarks.r2_03c.protocol import check_frozen, freeze_sources

    if not 0 < budget_usd <= 2:
        raise ValueError("Explicit approved --budget-usd (maximum 2) required")
    backend = Path.cwd()
    root = backend.parent / ".cache/r2-03c"
    corpus = build_fresh()
    if (root / "frozen-protocol.json").exists():
        check_frozen(backend, root)
    else:
        freeze_sources(backend, root)
    if (root / "fixture-manifest.json").exists():
        previous, _, _ = load_verified(root)
        if previous != corpus:
            raise ValueError("Existing fresh fixtures have different references")
        print("Reused verified fresh fixtures")
        return
    (root / "corpus.json").write_text(
        json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    result = generate.remote(corpus["cases"])
    (root / "audio").mkdir(exist_ok=True)
    for name, data in result.pop("audio").items():
        (root / "audio" / f"{name}.wav").write_bytes(data)
    (root / "fixture-manifest.json").write_text(json.dumps(result, indent=2))
    print(f"Saved {len(corpus['cases'])} fresh synthetic fixtures")
