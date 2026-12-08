"""CPU-only localhost smoke check: 1/2/3 s crops of seven cached synthetic clips.

No new audio, credentials, model downloads, confirmation, TTS or GPU calls.
Run from repository root: backend/.venv/Scripts/python.exe
backend/deploy/modal/language_detection_verify.py
"""

import hashlib
import io
import json
import time
import uuid
import wave
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
BASE = "http://127.0.0.1:3000/api/voice"
OUT = ROOT / ".cache/local-run/short-language-results.json"


def fixture(language):
    cohort = "r2-03" if language in {"en", "zh", "ms", "ta"} else "r2-03c"
    case = f"{language}_symptom" if cohort == "r2-03" else f"c_{language}_symptom"
    root = ROOT / ".cache" / cohort
    records = json.loads((root / "fixture-manifest.json").read_text(encoding="utf-8"))
    expected = next(x for x in records["manifest"] if x["id"] == case)
    data = (root / "audio" / f"{case}.wav").read_bytes()
    if hashlib.sha256(data).hexdigest() != expected["sha256"]:
        raise ValueError("Synthetic fixture checksum mismatch")
    return data


def crop(data, seconds):
    with wave.open(io.BytesIO(data)) as source:
        assert (
            source.getframerate(),
            source.getnchannels(),
            source.getsampwidth(),
        ) == (16000, 1, 2)
        pcm = source.readframes(source.getnframes())
    # Match the browser's energy gate: leading silence does not use the sample.
    import array
    import sys

    samples = array.array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    active = next(
        (
            i
            for i in range(0, len(samples), 320)
            if sum(x * x for x in samples[i : i + 320]) / len(samples[i : i + 320])
            >= 32768**2 * 10 ** (-45 / 10)
        ),
        0,
    )
    start = max(0, active - 1600)
    pcm = pcm[2 * start : 2 * (start + seconds * 16000)]
    output = io.BytesIO()
    with wave.open(output, "wb") as target:
        target.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        target.writeframes(pcm)
    return output.getvalue()


def main():
    token = None
    session = None
    results = []

    def request(path, data=None, content_type="application/json"):
        headers = {"Content-Type": content_type}
        if token:
            headers["Authorization"] = "Bearer " + token
        payload = json.dumps(data).encode() if isinstance(data, dict) else data
        with urlopen(
            Request(BASE + path, data=payload, headers=headers), timeout=160
        ) as r:
            return json.loads(r.read())

    try:
        created = request(
            "/sessions", {"survey_id": "patient_history", "consent": True}
        )
        session, token = created["session_id"], created["session_token"]
        for language in ("en", "zh", "ms", "ta", "bn", "tl", "id"):
            data = fixture(language)
            for seconds in (1, 2, 3):
                boundary = "fictional-" + uuid.uuid4().hex
                body = (
                    f"--{boundary}\r\nContent-Disposition: form-data; "
                    'name="audio"; filename="synthetic.wav"\r\n'
                    "Content-Type: audio/wav\r\n\r\n"
                ).encode()
                body += crop(data, seconds) + f"\r\n--{boundary}--\r\n".encode()
                started = time.perf_counter()
                try:
                    result = request(
                        f"/sessions/{session}/detect-language",
                        body,
                        "multipart/form-data; boundary=" + boundary,
                    )
                    # Explicit allowlist: no token, session ID or questionnaire text.
                    record = {
                        k: result.get(k)
                        for k in (
                            "language",
                            "score",
                            "runner_up_score",
                            "score_margin",
                            "needs_manual_selection",
                            "needs_confirmation",
                            "speech_seconds",
                            "selection_ms",
                            "classifier_ms",
                            "model_load_ms",
                            "preprocess_ms",
                        )
                    }
                    record["http_status"] = 200
                except HTTPError as exc:
                    record = {"http_status": exc.code}
                record.update(
                    expected=language,
                    clip_seconds=seconds,
                    elapsed_ms=round((time.perf_counter() - started) * 1000, 1),
                )
                results.append(record)
                print(json.dumps(record), flush=True)
    finally:
        stopped = False
        if session:
            try:
                request(f"/sessions/{session}/stop", {})
                stopped = True
            except Exception:
                pass
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(
            json.dumps(
                {
                    "fixture_kind": "reused synthetic TTS; one clip per language",
                    "gpu_calls": 0,
                    "session_stopped": stopped,
                    "results": results,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print("Saved sanitized synthetic smoke results; no language was confirmed.")


if __name__ == "__main__":
    main()
