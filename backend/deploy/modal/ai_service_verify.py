"""R2-07 bounded verification of the DEPLOYED internal AI service (local script).

Uses two existing fictional fixtures (no new audio, no accuracy benchmark):
auth rejection, health/readiness, CPU capabilities, cold and warm GPU inference,
then waits past the 60 s scaledown window and checks for zero containers.

Run from backend/:  uv run python deploy/modal/ai_service_verify.py
Reads AI_SERVICE_URL/AI_SERVICE_TOKEN from the gitignored .cache/r2-07/
ai-service.env; never prints the token.
"""

import hashlib
import http.client
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))

from app.service.client import AiServiceClient, AiServiceError  # noqa: E402

ROOT = BACKEND.parent
OUT = ROOT / ".cache" / "r2-07"
SESSION_EN = {
    "session_id": "fictional-verify",
    "language": "en",
    "language_revision": 1,
    "language_source": "manual",
}
SESSION_ZH = {**SESSION_EN, "language": "zh"}
MEDS = {
    "question_id": "medicines",
    "question_revision": 1,
    "text": "Which medicine do you take, at what dose and how often?",
    "fields": [
        {
            "name": "medication_name",
            "description": "Specific medicine name",
            "role": "medication_name",
        },
        {"name": "dosage", "description": "Amount and unit", "role": "dose"},
        {"name": "frequency", "description": "How often used", "role": "frequency"},
    ],
}
ALLERGY = {
    "question_id": "allergies",
    "question_revision": 1,
    "text": "What medicine are you allergic to and what reaction occurs?",
    "fields": [
        {
            "name": "allergen",
            "description": "Reported drug allergen",
            "role": "allergen",
        },
        {"name": "reaction", "description": "Reported reaction", "role": "reaction"},
    ],
}


def load_env():
    values = {}
    env_file = OUT / "ai-service.env"
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        key, _, value = line.partition("=")
        if key:
            values[key.strip()] = value.strip()
    return values["AI_SERVICE_URL"], values["AI_SERVICE_TOKEN"]


def fixtures():
    root = ROOT / ".cache" / "r2-03"
    manifest = json.loads((root / "fixture-manifest.json").read_text())["manifest"]
    audio = {}
    for case in ("en_medication", "zh_allergy"):
        record = next(item for item in manifest if item["id"] == case)
        data = (root / "audio" / (case + ".wav")).read_bytes()
        if hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise SystemExit("Existing fictional fixture changed: " + case)
        audio[case] = data
    return audio


def raw_status(url, method, path, headers=None, body=None):
    """Bypass the client to send deliberately bad/missing credentials."""
    parts = urlsplit(url)
    connection = http.client.HTTPSConnection(parts.hostname, timeout=60)
    try:
        connection.request(method, path, body, headers or {})
        response = connection.getresponse()
        data = json.loads(response.read() or b"{}")
        return (
            response.status,
            data.get("error", {}).get("code"),
            response.getheader("WWW-Authenticate"),
        )
    finally:
        connection.close()


def timed(results, name, fn):
    started = time.perf_counter()
    entry = {"step": name}
    try:
        value = fn()
        entry["ok"] = True
    except AiServiceError as exc:
        value = None
        entry.update(
            ok=False, http_status=exc.status, code=exc.code, component=exc.component
        )
    entry["client_seconds"] = round(time.perf_counter() - started, 3)
    results.append(entry)
    print(json.dumps(entry, ensure_ascii=False), flush=True)
    return entry, value


def summarize_inference(body):
    return {
        "status": body["status"],
        "native_transcript": body["native_transcript"],
        "english_translation": body["english_translation"],
        "fields": {
            name: {"value": item["value"], "assertion": item["assertion"]}
            for name, item in (
                (body.get("interpretation") or {}).get("fields") or {}
            ).items()
        },
        "issues": (body.get("interpretation") or {}).get("issues"),
        "server_latencies": body["latencies"],
        "requires_confirmation": body["requires_confirmation"],
        "patient_confirmed": body["patient_confirmed"],
        "accepted_record": body["accepted_record"],
        "errors": body["errors"],
    }


def containers():
    result = subprocess.run(
        [sys.executable, "-m", "modal", "container", "list", "--json", "-e", "main"],
        capture_output=True,
        text=True,
        timeout=90,
        env={**__import__("os").environ, "PYTHONUTF8": "1"},
    )
    try:
        rows = json.loads(result.stdout or "[]")
    except ValueError:
        return {"error": "unparseable container list"}
    return [row for row in rows if "voice-ai-service" in json.dumps(row)]


def main():
    url, token = load_env()
    audio = fixtures()
    client = AiServiceClient(url, token, retries=0)
    report = {
        "tested_at_utc": datetime.now(UTC).isoformat(),
        "url": url,
        "steps": [],
        "auth": {},
    }
    steps = report["steps"]

    # Gateway cold start (first request after deploy / idle).
    _, health = timed(steps, "health_cold_gateway", client.health)
    report["health"] = health

    # Unauthorized requests must be rejected before any work.
    report["auth"]["no_token_ready"] = raw_status(url, "GET", "/v1/ready")
    report["auth"]["wrong_token_ready"] = raw_status(
        url, "GET", "/v1/ready", {"Authorization": "Bearer wrong"}
    )
    report["auth"]["no_token_infer"] = raw_status(
        url, "POST", "/v1/answers/infer", {"Content-Type": "application/json"}, b"{}"
    )
    report["auth"]["wrong_token_tts"] = raw_status(
        url,
        "POST",
        "/v1/tts",
        {"Authorization": "Bearer wrong", "Content-Type": "application/json"},
        json.dumps({"text": "hello", "language": "en"}).encode(),
    )
    report["auth"]["unknown_path_no_token"] = raw_status(url, "GET", "/v1/admin")
    print(json.dumps(report["auth"]), flush=True)

    _, ready = timed(steps, "readiness_default_no_gpu", client.readiness)
    report["readiness_default"] = ready

    for case in ("en_medication", "zh_allergy"):
        _, value = timed(
            steps,
            "preprocess_" + case,
            lambda c=case: client.preprocess(audio[c], "audio/wav"),
        )
        report["preprocess_" + case] = value
        _, value = timed(
            steps,
            "detect_language_" + case,
            lambda c=case: client.detect_language(audio[c], "audio/wav"),
        )
        report["detect_" + case] = value and value["detection"]
    _, value = timed(
        steps,
        "translate_forward_zh",
        lambda: client.translate("我对青霉素过敏，会起皮疹。", "zh", "en"),
    )
    report["translate_forward"] = value and value["text"]
    _, value = timed(
        steps,
        "translate_reverse_zh",
        lambda: client.translate(
            "You reported an allergy to penicillin. Is that correct?", "en", "zh"
        ),
    )
    report["translate_reverse"] = value and value["text"]
    for attempt in ("first", "repeat"):
        _, value = timed(
            steps,
            "tts_zh_questionnaire_" + attempt,
            lambda: client.synthesize(
                "您今天主要有什么不舒服？",
                "zh",
                "questionnaire",
                "r2-07-verify.chief_complaint",
            ),
        )
        if value:
            data, meta = value
            report["tts_" + attempt] = {
                "bytes": len(data),
                "mp3_frame_sync": data[:2].hex(),
                **meta,
            }
    _, value = timed(
        steps, "tts_invalid_language_rejected", lambda: client.synthesize("x", "fr")
    )
    report["ready_before_gpu"] = client.readiness()["components"]["gpu_inference"]

    # GPU: first request is the cold start (container + both models).
    for name, case, session, question in [
        ("infer_cold_en_medication", "en_medication", SESSION_EN, MEDS),
        ("infer_warm_zh_allergy", "zh_allergy", SESSION_ZH, ALLERGY),
        ("infer_warm_en_medication", "en_medication", SESSION_EN, MEDS),
    ]:
        _, value = timed(
            steps,
            name,
            lambda c=case, s=session, q=question: client.infer_answer(
                audio[c], "audio/wav", s, q
            ),
        )
        report[name] = value and summarize_inference(value)
    _, value = timed(
        steps,
        "transcribe_warm_zh",
        lambda: client.transcribe(audio["zh_allergy"], "audio/wav", SESSION_ZH),
    )
    report["transcribe_warm_zh"] = value and {
        "status": value["status"],
        "text": value["native_transcript"],
        "seconds": value["seconds"],
    }
    _, value = timed(
        steps,
        "interpret_warm_en",
        lambda: client.interpret("I take metformin, 500 mg, twice a day.", MEDS),
    )
    report["interpret_warm_en"] = value and {
        "status": value["status"],
        "patient_confirmed": value["patient_confirmed"],
    }
    _, value = timed(steps, "readiness_gpu_warm", lambda: client.readiness(gpu=True))
    report["readiness_gpu_warm"] = value and value["components"]["gpu_inference"]

    # Scale-to-zero: wait beyond the 60 s scaledown window of both components.
    report["containers_immediately_after"] = containers()
    time.sleep(150)
    report["containers_after_150s_idle"] = containers()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "verify.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("containers after idle:", json.dumps(report["containers_after_150s_idle"]))
    print("Report:", OUT / "verify.json")


if __name__ == "__main__":
    main()
