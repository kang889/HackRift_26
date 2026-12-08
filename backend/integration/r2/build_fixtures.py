# ruff: noqa: E501
# Literal fixture payloads stay on one line each for readable JSON diffs.
"""Write fictional R2 integration fixtures (internal service + public-API mocks).

Run from backend/:  uv run python integration/r2/build_fixtures.py
All data is fictional. Internal fixtures are validated against the service
schemas by tests/test_ai_service.py. Public-mock fixtures illustrate R1's
PROPOSED public contract (BUILD section 7) and are not implemented by R2.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "fixtures"
PLACEHOLDER_AUDIO = "UklGRiQAAABXQVZFZm10IBAAAAABAAEAgD4AAAB9AAACABAAZGF0YQAAAAA="
PUBLIC_STATUS = "proposed (BUILD section 7); pending R1-01 — not implemented by R2"
FLAGS = {
    "requires_confirmation": True,
    "patient_confirmed": False,
    "accepted_record": False,
}
SESSION_ZH = {
    "session_id": "fictional-session-001",
    "language": "zh",
    "language_revision": 1,
    "language_source": "detected",
}
SESSION_EN = {**SESSION_ZH, "language": "en", "language_source": "manual"}
ALLERGY_Q = {
    "question_id": "allergies",
    "question_revision": 1,
    "questionnaire_version": "demo-0.1-unreviewed",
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
MEDS_Q = {
    "question_id": "medicines",
    "question_revision": 1,
    "questionnaire_version": "demo-0.1-unreviewed",
    "text": "Which medicine do you take, at what dose and how often?",
    "fields": [
        {
            "name": "medication_class",
            "description": "Reported form or generic class",
            "role": "medication_class",
        },
        {
            "name": "medication_name",
            "description": "Specific medicine name",
            "role": "medication_name",
        },
        {
            "name": "dosage",
            "description": "Amount with measurement unit",
            "role": "dose",
        },
        {"name": "frequency", "description": "How often used", "role": "frequency"},
    ],
}
QWEN_META = {
    "model": "qwen3-4b-instruct-2507-q8_0",
    "finish_reason": "stop",
    "thinking_enabled": False,
}
NO_HEDGE = {"explicit": False, "evidence": ""}


def fv(value, evidence, assertion="present"):
    return {"value": value, "evidence": evidence, "assertion": assertion}


def err(component, code, retryable, fields=()):
    return {
        "component": component,
        "code": code,
        "retryable": retryable,
        "fields": list(fields),
    }


def error_body(request_id, detail, fallback=None):
    body = {"status": "error", "request_id": request_id, "error": detail}
    if fallback:
        body["fallback"] = fallback
    return body


ALLERGY_INTERPRETATION = {
    "fields": {
        "allergen": fv("penicillin", "I'm allergic to penicillin"),
        "reaction": fv("a rash", "so I get a rash"),
    },
    "uncertainty": NO_HEDGE,
    "issues": [],
    "seconds": 1.801,
    "metadata": QWEN_META,
    "provisional": True,
}
TABLETS_INTERPRETATION = {
    "fields": {
        "medication_class": fv("tablets", "I take some tablets every day"),
        "medication_name": fv(None, "", "insufficient_detail"),
        "dosage": fv(None, "", "insufficient_detail"),
        "frequency": fv("every day", "I take some tablets every day"),
    },
    "uncertainty": NO_HEDGE,
    "issues": [],
    "seconds": 2.104,
    "metadata": QWEN_META,
    "provisional": True,
}

INTERNAL = {
    "health": (
        "GET /v1/health",
        200,
        None,
        {"status": "ok", "service": "voice-ai-service", "api_version": "v1"},
    ),
    "readiness_cold": (
        "GET /v1/ready",
        200,
        None,
        {
            "status": "ready",
            "request_id": "fx-ready-1",
            "api_version": "v1",
            "supported_languages": ["en", "zh", "ms", "ta", "bn", "tl", "id"],
            "components": {
                "audio_decoder": {"state": "ready", "detail": None, "metadata": None},
                "language_id": {
                    "state": "not_loaded",
                    "detail": "Loads on first use; pass language_id=true to preload.",
                    "metadata": None,
                },
                "translator": {"state": "configured", "detail": None, "metadata": None},
                "tts": {
                    "state": "configured",
                    "detail": None,
                    "metadata": {
                        "voices": {
                            "en": "en-SG-LunaNeural",
                            "zh": "zh-CN-XiaoxiaoNeural",
                            "ms": "ms-MY-YasminNeural",
                            "ta": "ta-SG-VenbaNeural",
                            "bn": "bn-IN-TanishaaNeural",
                            "tl": "fil-PH-BlessicaNeural",
                            "id": "id-ID-GadisNeural",
                        }
                    },
                },
                "gpu_inference": {
                    "state": "not_checked",
                    "detail": "Scales to zero; pass gpu=true to start or verify it.",
                    "metadata": None,
                },
            },
        },
    ),
    "preprocess_ok": (
        "POST /v1/audio/preprocess",
        200,
        {"audio_base64": PLACEHOLDER_AUDIO, "content_type": "audio/webm;codecs=opus"},
        {
            "status": "ok",
            "request_id": "fx-pre-1",
            "audio": {
                "duration_seconds": 3.075,
                "rms_dbfs": -21.4,
                "sample_rate": 16000,
                "channels": 1,
                "format": "pcm_s16le_wav",
            },
        },
    ),
    "detect_language_zh": (
        "POST /v1/audio/detect-language",
        200,
        {"audio_base64": PLACEHOLDER_AUDIO, "content_type": "audio/webm;codecs=opus"},
        {
            "status": "ok",
            "request_id": "fx-lid-1",
            "audio": {
                "duration_seconds": 3.075,
                "rms_dbfs": -21.4,
                "sample_rate": 16000,
                "channels": 1,
                "format": "pcm_s16le_wav",
            },
            "detection": {
                "language": "zh",
                "score": 1.0,
                "supported": True,
                "needs_manual_selection": False,
                "detected_label": "zh: Chinese",
                "needs_confirmation": True,
            },
            "persisted": False,
        },
    ),
    "detect_language_manual_selection": (
        "POST /v1/audio/detect-language",
        200,
        {"audio_base64": PLACEHOLDER_AUDIO, "content_type": "audio/mp4"},
        {
            "status": "ok",
            "request_id": "fx-lid-2",
            "audio": {
                "duration_seconds": 2.4,
                "rms_dbfs": -30.2,
                "sample_rate": 16000,
                "channels": 1,
                "format": "pcm_s16le_wav",
            },
            "detection": {
                "language": None,
                "score": 0.81,
                "supported": False,
                "needs_manual_selection": True,
                "detected_label": "jw: Javanese",
                "needs_confirmation": True,
            },
            "persisted": False,
        },
    ),
    "transcribe_zh": (
        "POST /v1/transcribe",
        200,
        {
            "audio_base64": PLACEHOLDER_AUDIO,
            "content_type": "audio/webm;codecs=opus",
            "session": SESSION_ZH,
        },
        {
            "status": "ok",
            "request_id": "fx-asr-1",
            "session": SESSION_ZH,
            "native_transcript": "我对青霉素过敏,会起皮疹。",
            "seconds": 0.559,
            "metadata": {
                "language": "zh",
                "duration": 3.075,
                "model": "whisper-large-v3",
                "compute_type": "float16",
                "task": "transcribe",
            },
            "errors": [],
        },
    ),
    "transcribe_unresolved": (
        "POST /v1/transcribe",
        200,
        {
            "audio_base64": PLACEHOLDER_AUDIO,
            "content_type": "audio/webm;codecs=opus",
            "session": SESSION_ZH,
        },
        {
            "status": "unresolved",
            "request_id": "fx-asr-2",
            "session": SESSION_ZH,
            "native_transcript": None,
            "seconds": None,
            "metadata": {},
            "errors": [err("whisper", "empty_transcript", False)],
        },
    ),
    "translate_forward_zh": (
        "POST /v1/translate",
        200,
        {
            "text": "我对青霉素过敏,会起皮疹。",
            "source_language": "zh",
            "target_language": "en",
        },
        {
            "status": "ok",
            "request_id": "fx-tr-1",
            "text": "I'm allergic to penicillin, so I get a rash.",
            "original_text": "我对青霉素过敏,会起皮疹。",
            "source_language": "zh",
            "target_language": "en",
            "bypassed": False,
            "seconds": 0.977,
            "provisional": True,
        },
    ),
    "translate_reverse_zh": (
        "POST /v1/translate",
        200,
        {
            "text": "You reported an allergy to penicillin. Is that correct?",
            "source_language": "en",
            "target_language": "zh",
        },
        {
            "status": "ok",
            "request_id": "fx-tr-2",
            "text": "你报告了对青霉素过敏。是这样吗？",
            "original_text": "You reported an allergy to penicillin. Is that correct?",
            "source_language": "en",
            "target_language": "zh",
            "bypassed": False,
            "seconds": 0.861,
            "provisional": True,
        },
    ),
    "interpret_allergy_provisional": (
        "POST /v1/interpret",
        200,
        {
            "english_text": "I'm allergic to penicillin, so I get a rash.",
            "question": ALLERGY_Q,
        },
        {
            "status": "provisional",
            "request_id": "fx-int-1",
            "question_id": "allergies",
            "question_revision": 1,
            "interpretation": ALLERGY_INTERPRETATION,
            "errors": [],
            **FLAGS,
        },
    ),
    "interpret_tablets_unresolved": (
        "POST /v1/interpret",
        200,
        {
            "english_text": "At the moment, I take some tablets every day.",
            "question": MEDS_Q,
        },
        {
            "status": "unresolved",
            "request_id": "fx-int-2",
            "question_id": "medicines",
            "question_revision": 1,
            "interpretation": TABLETS_INTERPRETATION,
            "errors": [err("qwen", "interpretation_requires_review", False)],
            **FLAGS,
        },
    ),
    "infer_answer_zh_allergy": (
        "POST /v1/answers/infer",
        200,
        {
            "audio_base64": PLACEHOLDER_AUDIO,
            "content_type": "audio/webm;codecs=opus",
            "session": SESSION_ZH,
            "question": ALLERGY_Q,
        },
        {
            "status": "provisional",
            "request_id": "fx-inf-1",
            "session_id": "fictional-session-001",
            "language": "zh",
            "language_revision": 1,
            "question_id": "allergies",
            "question_revision": 1,
            "native_transcript": "我对青霉素过敏,会起皮疹。",
            "english_translation": "I'm allergic to penicillin, so I get a rash.",
            "interpretation": ALLERGY_INTERPRETATION,
            "latencies": {
                "whisper": 0.559,
                "translator": 0.977,
                "qwen": 1.801,
                "total": 3.337,
            },
            "metadata": {"translator": {"bypassed": False, "http_status": 200}},
            "errors": [],
            **FLAGS,
        },
    ),
    "infer_answer_en_negatives": (
        "POST /v1/answers/infer",
        200,
        {
            "audio_base64": PLACEHOLDER_AUDIO,
            "content_type": "audio/wav",
            "session": SESSION_EN,
            "question": {
                **ALLERGY_Q,
                "question_id": "regular_medicines_and_allergies",
                "text": "Do you take regular medicines, and do you have any known medicine allergies?",
                "fields": [
                    {
                        "name": "regular_medicines",
                        "description": "Whether regular medicines are taken",
                        "role": "medication_name",
                    },
                    {
                        "name": "known_drug_allergies",
                        "description": "Known drug allergies",
                        "role": "allergen",
                    },
                ],
            },
        },
        {
            "status": "provisional",
            "request_id": "fx-inf-2",
            "session_id": "fictional-session-001",
            "language": "en",
            "language_revision": 1,
            "question_id": "regular_medicines_and_allergies",
            "question_revision": 1,
            "native_transcript": "I do not take any regular medicines, and I have no known drug allergies.",
            "english_translation": "I do not take any regular medicines, and I have no known drug allergies.",
            "interpretation": {
                "fields": {
                    "regular_medicines": fv(
                        None, "I do not take any regular medicines", "absent"
                    ),
                    "known_drug_allergies": fv(
                        None, "I have no known drug allergies", "absent"
                    ),
                },
                "uncertainty": NO_HEDGE,
                "issues": [],
                "seconds": 1.92,
                "metadata": QWEN_META,
                "provisional": True,
            },
            "latencies": {
                "whisper": 1.31,
                "translator": 0.0,
                "qwen": 1.92,
                "total": 3.23,
            },
            "metadata": {"translator": {"bypassed": True, "http_status": None}},
            "errors": [],
            **FLAGS,
        },
    ),
    "infer_answer_translator_timeout": (
        "POST /v1/answers/infer",
        504,
        {
            "audio_base64": PLACEHOLDER_AUDIO,
            "content_type": "audio/webm;codecs=opus",
            "session": SESSION_ZH,
            "question": ALLERGY_Q,
        },
        {
            "status": "error",
            "request_id": "fx-inf-3",
            "session_id": "fictional-session-001",
            "language": "zh",
            "language_revision": 1,
            "question_id": "allergies",
            "question_revision": 1,
            "native_transcript": "我对青霉素过敏,会起皮疹。",
            "english_translation": None,
            "interpretation": None,
            "latencies": {"whisper": 0.56, "translator": 12.0, "total": 12.6},
            "metadata": {},
            "errors": [err("translator", "translator_timeout", True)],
            **FLAGS,
        },
    ),
    "tts_questionnaire_ok": (
        "POST /v1/tts",
        200,
        {
            "text": "您今天主要有什么不舒服？",
            "language": "zh",
            "kind": "questionnaire",
            "prompt_id": "chief_complaint.v1",
        },
        {
            "content_type": "audio/mpeg",
            "body": "<MP3 bytes>",
            "headers": {
                "X-TTS-Voice": "zh-CN-XiaoxiaoNeural",
                "X-TTS-Locale": "zh-CN",
                "X-TTS-Language": "zh",
                "X-TTS-Kind": "questionnaire",
                "X-TTS-Cached": "false",
                "X-TTS-Seconds": "0.665",
            },
        },
    ),
    "tts_failure_display_text": (
        "POST /v1/tts",
        502,
        {
            "text": "你报告了对青霉素过敏。是这样吗？",
            "language": "zh",
            "kind": "confirmation",
        },
        error_body(
            "fx-tts-2", err("tts", "tts_synthesis_failed", True), "display_text"
        ),
    ),
    "error_unauthorized": (
        "POST /v1/answers/infer",
        401,
        None,
        error_body("fx-err-1", err("auth", "unauthorized", False)),
    ),
    "error_gpu_busy": (
        "POST /v1/answers/infer",
        429,
        None,
        error_body("fx-err-2", err("gpu", "gpu_busy", True)),
    ),
    "error_invalid_request": (
        "POST /v1/answers/infer",
        422,
        None,
        error_body(
            "fx-err-3",
            err(
                "request", "invalid_request", False, ["body.session.language_revision"]
            ),
        ),
    ),
    "error_audio_too_large": (
        "POST /v1/answers/infer",
        413,
        None,
        error_body("fx-err-4", err("audio", "audio_too_large", False)),
    ),
    "error_silent_audio": (
        "POST /v1/audio/detect-language",
        422,
        None,
        error_body("fx-err-5", err("audio", "silent_or_too_quiet_audio", False)),
    ),
}

REPLY = {
    "text": "您今天主要有什么不舒服？",
    "language": "zh",
    "prompt_id": "chief_complaint.v1",
    "audio_url": "/api/voice/sessions/fictional-session-001/prompts/chief_complaint.v1/audio",
    "fallback_audio_url": "/audio/zh/chief_complaint.mp3",
}
PENDING = {
    "id": "pending-7f3a",
    "revision": 1,
    "question_id": "allergies",
    "native_transcript": "我对青霉素过敏,会起皮疹。",
    "english_translation": "I'm allergic to penicillin, so I get a rash.",
    "provisional_interpretation": ALLERGY_INTERPRETATION["fields"],
    "confirmation_text": "你报告了对青霉素过敏，会起皮疹。是这样吗？",
    "confirmation_state": "awaiting_confirmation",
    "validation_issues": [],
}
PUBLIC = {
    "detect_language": (
        "POST /sessions/{id}/detect-language",
        200,
        None,
        {
            "language": "zh",
            "score": 1.0,
            "needs_confirmation": True,
            "supported": True,
            "needs_manual_selection": False,
            "detected_label": "zh: Chinese",
            "language_revision": 0,
        },
        "confirming",
    ),
    "confirm_language": (
        "POST /sessions/{id}/confirm-language",
        200,
        {"language": "zh", "source": "detected", "expected_language_revision": 0},
        {
            "language": "zh",
            "language_revision": 1,
            "question": {
                "id": "chief_complaint",
                "text": "您今天主要有什么不舒服？",
                "type": "free_text",
                "reply": REPLY,
            },
        },
        "speaking",
    ),
    "answer_pending_confirmation": (
        "POST /sessions/{id}/answers",
        200,
        None,
        {
            "status": "pending_confirmation",
            "answer_en": "I'm allergic to penicillin, so I get a rash.",
            "next_question": None,
            "reply": {
                **REPLY,
                "text": PENDING["confirmation_text"],
                "prompt_id": "confirm-pending-7f3a-r1",
                "audio_url": "/api/voice/sessions/fictional-session-001/prompts/confirm-pending-7f3a-r1/audio",
                "fallback_audio_url": None,
            },
            "progress": {"answered": 2, "total": 12},
            "pending_answer": PENDING,
        },
        "awaiting_answer_confirmation",
    ),
    "answer_clarify_once": (
        "POST /sessions/{id}/answers",
        200,
        None,
        {
            "status": "clarify",
            "answer_en": "At the moment, I take some tablets every day.",
            "next_question": None,
            "reply": {
                **REPLY,
                "text": "这些药片叫什么名字？",
                "prompt_id": "medicines.clarify_name.v1",
                "audio_url": "/api/voice/sessions/fictional-session-001/prompts/medicines.clarify_name.v1/audio",
                "fallback_audio_url": "/audio/zh/medicines_clarify_name.mp3",
            },
            "progress": {"answered": 3, "total": 12},
        },
        "clarifying",
    ),
    "confirm_decision_saved": (
        "POST /sessions/{id}/answers/{pending_id}/confirm",
        200,
        {"revision": 1, "request_id": "req-0042", "action": "confirm"},
        {
            "status": "saved",
            "answer_en": "Allergic to penicillin; reaction: rash.",
            "next_question": {
                "id": "medicines",
                "text": "您平时服用什么药物？剂量和次数是多少？",
                "type": "free_text",
                "reply": {
                    **REPLY,
                    "text": "您平时服用什么药物？剂量和次数是多少？",
                    "prompt_id": "medicines.v1",
                },
            },
            "reply": {
                **REPLY,
                "text": "您平时服用什么药物？剂量和次数是多少？",
                "prompt_id": "medicines.v1",
            },
            "progress": {"answered": 3, "total": 12},
        },
        "speaking",
    ),
    "reject_decision": (
        "POST /sessions/{id}/answers/{pending_id}/confirm",
        200,
        {"revision": 1, "request_id": "req-0043", "action": "reject"},
        {
            "status": "rejected",
            "answer_en": None,
            "next_question": None,
            "reply": REPLY,
            "progress": {"answered": 2, "total": 12},
        },
        "listening",
    ),
    "stale_confirmation_409": (
        "POST /sessions/{id}/answers/{pending_id}/confirm",
        409,
        {"revision": 1, "request_id": "req-0044", "action": "confirm"},
        {"error": {"code": "stale_pending_revision", "current_revision": 2}},
        "awaiting_answer_confirmation",
    ),
    "ai_unavailable_retry": (
        "POST /sessions/{id}/answers",
        503,
        None,
        {
            "status": "retry",
            "error": {"code": "ai_service_unavailable", "retryable": True},
            "next_question": None,
            "progress": {"answered": 2, "total": 12},
        },
        "retry",
    ),
    "prompt_audio_fallback": (
        "GET /sessions/{id}/prompts/{prompt_id}/audio",
        502,
        None,
        {
            "error": {"code": "tts_synthesis_failed"},
            "fallback": "display_text",
            "fallback_audio_url": "/audio/zh/chief_complaint.mp3",
        },
        "speaking",
    ),
}


def main():
    """Input: none | Action: (re)write fixture files | Output: files on disk."""
    for folder in ("internal", "public_mock"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
        for stale in (ROOT / folder).glob("*.json"):
            stale.unlink()
    for name, (endpoint, status, request, response) in INTERNAL.items():
        write(
            "internal",
            name,
            {
                "endpoint": endpoint,
                "http_status": status,
                "request": request,
                "response": response,
            },
        )
    for name, (endpoint, status, request, response, ui_state) in PUBLIC.items():
        write(
            "public_mock",
            name,
            {
                "endpoint": endpoint,
                "contract_status": PUBLIC_STATUS,
                "http_status": status,
                "request": request,
                "response": response,
                "suggested_ui_state": ui_state,
            },
        )
    print(f"Wrote {len(INTERNAL)} internal and {len(PUBLIC)} public-mock fixtures")


def write(folder, name, data):
    data = {"fictional": True, **data}
    (ROOT / folder / (name + ".json")).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
