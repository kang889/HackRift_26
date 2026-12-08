"""Pinned, verified artifact handling; no downloads on inference startup."""

import hashlib
import json
import urllib.request
from pathlib import Path


def load_pins(path="/opt/model-pins.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_file(path, expected, full=True):
    path = Path(path)
    if not path.is_file() or path.stat().st_size != expected["size"]:
        raise ValueError(f"Missing or wrong-size artifact: {path.name}")
    if full:
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected["sha256"]:
            raise ValueError(f"Checksum mismatch: {path.name}")
    if path.suffix == ".gguf":
        with path.open("rb") as stream:
            if stream.read(4) != b"GGUF":
                raise ValueError(f"Not a GGUF file: {path.name}")


def prepare(root="/models"):
    from huggingface_hub import hf_hub_download

    pins = load_pins()
    root = Path(root)
    records = []
    for model in pins["models"].values():
        directory = root / model["directory"]
        for expected in model["files"]:
            path = directory / expected["name"]
            try:
                verify_file(path, expected)
                action = "reused"
            except ValueError:
                path = Path(
                    hf_hub_download(
                        repo_id=model["repo"],
                        filename=expected["name"],
                        revision=model["revision"],
                        local_dir=str(directory),
                        force_download=path.exists(),
                    )
                )
                verify_file(path, expected)
                action = "downloaded"
            records.append({"file": str(path), "action": action, **expected})
            print(f"Verified {path.name}: {action}", flush=True)
    fixture = pins["fixture"]
    path = root / "fixtures" / fixture["name"]
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        verify_file(path, fixture)
    except ValueError:
        with urllib.request.urlopen(fixture["url"], timeout=60) as response:
            path.write_bytes(response.read(fixture["size"] + 1))
        verify_file(path, fixture)
    manifest = {"pins": pins, "verified_files": records, "fixture_verified": True}
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def check_prepared(root="/models"):
    """Check manifest identity and file sizes; full hashes were checked at download."""
    pins = load_pins()
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest["pins"] != pins:
        raise ValueError("Volume revisions differ from pins; run download_models first")
    for model in pins["models"].values():
        for expected in model["files"]:
            verify_file(
                root / model["directory"] / expected["name"], expected, full=False
            )
    verify_file(root / "fixtures" / pins["fixture"]["name"], pins["fixture"])
    return pins
