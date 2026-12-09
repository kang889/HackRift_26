"""One-command check of the real AI service. Run: uv run python check_ai.py
Reads AI_SERVICE_TOKEN / AI_SERVICE_URL from the environment, backend/.env.local or
backend/.env. Prints which call fails and why. Never prints the token."""
# ruff: noqa: E402, E501

import io
import math
import struct
import wave

from app.main import _load_env_files
from app.service.client import AiServiceClient, AiServiceError

_load_env_files()


def tone():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(
            b"".join(
                struct.pack("<h", int(8000 * math.sin(i / 8))) for i in range(16000 * 2)
            )
        )
    return buf.getvalue()


try:
    client = AiServiceClient()
except ValueError as exc:
    raise SystemExit(f"FAIL setup: {exc}") from None

question = {
    "question_id": "chief_complaint",
    "question_revision": None,
    "text": "What is bothering you the most today?",
    "fields": [{"name": "complaint", "description": "Main concern", "role": "text"}],
}
state = {
    "session_id": "check",
    "language": "en",
    "language_revision": 1,
    "language_source": "manual",
}
checks = {
    "health": lambda: client.health(),
    "ready (gpu)": lambda: client.readiness(gpu=True),
    "translate en->zh": lambda: client.translate("Hello", "en", "zh"),
    "tts": lambda: client.synthesize("Hello", "en"),
    "detect-language": lambda: client.detect_language(tone(), "audio/wav"),
    "answers/infer": lambda: client.infer_answer(tone(), "audio/wav", state, question),
}
for name, call in checks.items():
    try:
        call()
        print(f"OK   {name}")
    except AiServiceError as exc:
        print(f"FAIL {name}: {exc} retryable={exc.retryable} id={exc.request_id}")
    except Exception as exc:  # network, DNS, timeouts
        print(f"FAIL {name}: {type(exc).__name__}: {exc}")

# Every real survey question through the same call the app makes.
from types import SimpleNamespace

from app import ai as adapter
from app.intake import intake_survey
from app.survey import load_survey

for q in intake_survey(load_survey()).questions:
    ctx = SimpleNamespace(
        question_id=q.id,
        text=q.text["en"] if isinstance(q.text, dict) else q.text,
        fields=[
            SimpleNamespace(name=f.name, description=f.description, role=f.role)
            for f in q.fields
        ],
    )
    try:
        client.infer_answer(tone(), "audio/wav", state, adapter._question(ctx))
        print(f"OK   infer {q.id}")
    except AiServiceError as exc:
        fields = ((exc.body or {}).get("error") or {}).get("fields")
        print(f"FAIL infer {q.id}: {exc} fields={fields}")
