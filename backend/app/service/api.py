"""Internal, authenticated AI service (R2-07). Not R1's public application API.

No persistence, sessions, confirmation transactions or questionnaire progression.
Callers (R1's backend only) supply confirmed language, revisions and question
definitions; every interpretation is returned as provisional.
"""

import asyncio
import base64
import binascii
import contextlib
import hmac
import inspect
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.audio import AudioError
from app.confirmation import prepare_english
from app.inference.types import InferenceFailure
from app.language_id import LanguageIdUnavailable
from app.service import schemas as s
from app.service.backends import as_dict
from app.service.errors import (
    ServiceError,
    error_item,
    from_exception,
    inference_status,
)

SERVICE_NAME = "voice-ai-service"
SERVICE_VERSION = "r2-07"
# Exact URL reported by `modal deploy` (workspace kang889, environment main).
DEPLOYED_URL = "https://kang889--voice-ai-service-ap.ap-south.modal.run"
PUBLIC_PATHS = frozenset({"/v1/health"})
REQUEST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
# GPU deadlines include a possible cold start and stay below Modal's 150 s
# synchronous web-request limit. Worker-level model timeouts (30 s) are shorter.
DEFAULT_DEADLINES = {
    "preprocess": 20.0,
    "detect_language": 45.0,
    "translate": 30.0,
    "tts": 30.0,
    "transcribe": 140.0,
    "interpret": 140.0,
    "infer_answer": 140.0,
    "readiness": 140.0,
}


@dataclass(frozen=True)
class ServiceSettings:
    """Configuration only; the token comes from the Modal secret, never code."""

    auth_token: str | None = field(default=None, repr=False)
    max_body_bytes: int = 4_200_000
    gpu_slots: int = 1
    cpu_slots: int = 2
    network_slots: int = 8
    deadlines: dict = field(default_factory=lambda: dict(DEFAULT_DEADLINES))

    @classmethod
    def from_env(cls, env=None, **overrides):
        """Input: environment | Action: read AI_SERVICE_TOKEN | Output: settings."""
        token = (env if env is not None else os.environ).get("AI_SERVICE_TOKEN", "")
        return cls(auth_token=token.strip() or None, **overrides)


class Gate:
    """Non-queueing concurrency bound; event-loop thread only. Busy → 429."""

    def __init__(self, name, slots):
        if slots < 1:
            raise ValueError("At least one slot required")
        self.name, self.free = name, slots

    @contextlib.contextmanager
    def hold(self):
        if self.free <= 0:
            raise ServiceError(429, self.name, self.name + "_busy")
        self.free -= 1
        try:
            yield
        finally:
            self.free += 1


def _json_error(request_id, error, fallback=None):
    body = {"status": "error", "request_id": request_id, "error": error.detail()}
    if fallback:
        body["fallback"] = fallback
    headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else None
    return JSONResponse(body, error.status, headers=headers)


class Guard:
    """Pure ASGI guard: request ID, bearer auth and body bound BEFORE parsing.

    Unauthenticated callers cannot make the service buffer or decode uploads.
    """

    def __init__(self, app, settings):
        self.app, self.settings = app, settings

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {
            key.decode("latin-1").lower(): value.decode("latin-1")
            for key, value in scope.get("headers", [])
        }
        request_id = headers.get("x-request-id", "")
        if not REQUEST_ID.fullmatch(request_id):
            request_id = uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        started = False

        async def send_with_id(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                message["headers"] = [
                    *message.get("headers", []),
                    (b"x-request-id", request_id.encode()),
                    (b"cache-control", b"no-store"),
                ]
            await send(message)

        async def reply(error):
            await _json_error(request_id, error)(scope, receive, send_with_id)

        if scope["path"] not in PUBLIC_PATHS:
            error = self._authenticate(headers.get("authorization", ""))
            if error is not None:
                return await reply(error)
        limit = self.settings.max_body_bytes
        declared = headers.get("content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > limit):
            return await reply(ServiceError(413, "request", "request_too_large"))
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return None
            body += message.get("body", b"")
            if len(body) > limit:
                return await reply(ServiceError(413, "request", "request_too_large"))
            more = message.get("more_body", False)
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        try:
            await self.app(scope, replay, send_with_id)
        except Exception:
            # No traceback, provider body or patient text leaves the service.
            if not started:
                await reply(ServiceError(500, "service", "internal_error"))

    def _authenticate(self, header):
        expected = self.settings.auth_token
        if not expected:
            return ServiceError(503, "auth", "service_auth_not_configured")
        scheme, _, token = header.partition(" ")
        token = token.strip()
        if (
            scheme.lower() != "bearer"
            or not token
            or not hmac.compare_digest(token.encode(), expected.encode())
        ):
            return ServiceError(401, "auth", "unauthorized")
        return None


ERROR_RESPONSES = {
    status: {"model": s.ErrorResponse, "description": description}
    for status, description in {
        401: "Missing or invalid bearer token",
        413: "Request or audio too large",
        415: "Unsupported or mismatched audio container/codec/MIME",
        422: "Invalid request, audio or language",
        429: "Capability busy; retry later",
        502: "Upstream model/provider failure",
        503: "Capability or configuration unavailable",
        504: "Deadline exceeded",
    }.items()
}


def create_app(backends, settings):
    """Input: capability backends, settings | Action: build ASGI app | Output: app.

    The returned FastAPI app is wrapped by Guard for auth/size/request IDs.
    """
    app = FastAPI(
        title="Voice Survey internal AI service",
        version=SERVICE_VERSION,
        description=(
            "Internal, server-to-server AI capabilities for R1's backend. Not the "
            "public application API. All interpretations are provisional and "
            "require explicit patient confirmation through R1."
        ),
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(Guard, settings=settings)
    gates = {
        "gpu": Gate("gpu", settings.gpu_slots),
        "cpu": Gate("cpu", settings.cpu_slots),
        "network": Gate("network", settings.network_slots),
    }

    def rid(request):
        return request.scope.get("state", {}).get("request_id") or uuid.uuid4().hex

    async def run(capability, gate, fn, *args):
        # Input: capability/gate/fn | Action: bounded call | Output: fn result.
        with gates[gate].hold():
            if inspect.iscoroutinefunction(fn):
                awaitable = fn(*args)
            else:
                awaitable = run_in_threadpool(fn, *args)
            try:
                return await asyncio.wait_for(awaitable, settings.deadlines[capability])
            except TimeoutError:
                raise ServiceError(
                    504, capability, capability + "_deadline_exceeded"
                ) from None

    def ok(model, payload, status=200):
        data = model.model_validate(payload).model_dump(mode="json")
        return JSONResponse(data, status)

    def decode(audio_base64):
        try:
            return base64.b64decode(audio_base64, validate=True)
        except (binascii.Error, ValueError):
            raise ServiceError(422, "audio", "invalid_audio_base64") from None

    def audio_info(audio):
        return {
            "duration_seconds": round(audio.duration_seconds, 4),
            "rms_dbfs": round(audio.rms_dbfs, 2),
        }

    @app.exception_handler(ServiceError)
    async def _service_error(request, exc):
        return _json_error(rid(request), exc)

    @app.exception_handler(AudioError)
    @app.exception_handler(LanguageIdUnavailable)
    @app.exception_handler(InferenceFailure)
    async def _adapter_error(request, exc):
        return _json_error(rid(request), from_exception(exc))

    @app.exception_handler(RequestValidationError)
    async def _invalid(request, exc):
        # Locations only. Input values are never echoed (may contain patient text).
        fields = sorted(
            {".".join(str(p) for p in item.get("loc", ())) for item in exc.errors()}
        )[:20]
        return _json_error(
            rid(request),
            ServiceError(422, "request", "invalid_request", fields=fields),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request, exc):
        code = {404: "not_found", 405: "method_not_allowed"}.get(
            exc.status_code, "http_error"
        )
        return _json_error(rid(request), ServiceError(exc.status_code, "request", code))

    # ---------------- health and readiness ----------------

    @app.get("/v1/health", response_model=s.HealthResponse, tags=["operations"])
    async def health():
        """Unauthenticated liveness only; reveals no configuration."""
        return {"status": "ok", "service": SERVICE_NAME, "api_version": s.API_VERSION}

    @app.get(
        "/v1/ready",
        response_model=s.ReadinessResponse,
        responses=ERROR_RESPONSES,
        tags=["operations"],
    )
    async def ready(
        request: Request,
        gpu: bool = Query(False, description="Start/verify the GPU worker."),
        language_id: bool = Query(False, description="Preload SpeechBrain."),
    ):
        """Component readiness. Default does not load models or start the GPU."""
        try:
            components = await asyncio.wait_for(
                backends.readiness(include_gpu=gpu, load_language_id=language_id),
                settings.deadlines["readiness"],
            )
        except TimeoutError:
            raise ServiceError(
                504, "readiness", "readiness_deadline_exceeded"
            ) from None
        degraded = any(
            item["state"] in {"unavailable", "not_configured"}
            for item in components.values()
        )
        return ok(
            s.ReadinessResponse,
            {
                "status": "degraded" if degraded else "ready",
                "request_id": rid(request),
                "api_version": s.API_VERSION,
                "supported_languages": s.SERVICE_LANGUAGES,
                "components": components,
            },
        )

    # ---------------- audio and language detection (CPU) ----------------

    @app.post(
        "/v1/audio/preprocess",
        response_model=s.PreprocessResponse,
        responses=ERROR_RESPONSES,
        tags=["audio"],
    )
    async def preprocess(request: Request, body: s.PreprocessRequest):
        """Validate and normalize browser audio to 16 kHz mono PCM WAV (CPU)."""
        audio = await run(
            "preprocess",
            "cpu",
            backends.preprocess,
            decode(body.audio_base64),
            body.content_type,
        )
        return ok(
            s.PreprocessResponse,
            {"request_id": rid(request), "audio": audio_info(audio)},
        )

    @app.post(
        "/v1/audio/detect-language",
        response_model=s.DetectLanguageResponse,
        responses=ERROR_RESPONSES,
        tags=["audio"],
    )
    async def detect_language(request: Request, body: s.DetectLanguageRequest):
        """Suggest a language (CPU SpeechBrain). Never persists or confirms."""

        def work(data, content_type):
            from dataclasses import replace
            from time import perf_counter

            started = perf_counter()
            audio = backends.preprocess(data, content_type)
            preprocess_ms = (perf_counter() - started) * 1000
            detection = backends.detect_language(audio)
            # Preserve injectable dict backends used by contract tests.
            if isinstance(detection, dict):
                detection = {**detection, "preprocess_ms": preprocess_ms}
            else:
                detection = replace(detection, preprocess_ms=preprocess_ms)
            return audio, detection

        audio, detection = await run(
            "detect_language", "cpu", work, decode(body.audio_base64), body.content_type
        )
        return ok(
            s.DetectLanguageResponse,
            {
                "request_id": rid(request),
                "audio": audio_info(audio),
                "detection": as_dict(detection),
            },
        )

    # ---------------- transcription (GPU) ----------------

    @app.post(
        "/v1/transcribe",
        response_model=s.TranscribeResponse,
        responses=ERROR_RESPONSES,
        tags=["inference"],
    )
    async def transcribe(request: Request, body: s.TranscribeRequest):
        """Native-language Whisper transcript using the CONFIRMED language."""
        if gates["gpu"].free <= 0:
            raise ServiceError(429, "gpu", "gpu_busy")  # Before any CPU work.
        audio = await run(
            "preprocess",
            "cpu",
            backends.preprocess,
            decode(body.audio_base64),
            body.content_type,
        )
        payload = {"request_id": rid(request), "session": body.session.model_dump()}
        try:
            result = as_dict(
                await run(
                    "transcribe",
                    "gpu",
                    backends.transcribe,
                    audio,
                    body.session.language,
                )
            )
        except InferenceFailure as exc:
            if not exc.unresolved:
                raise
            return ok(
                s.TranscribeResponse,
                {
                    **payload,
                    "status": "unresolved",
                    "native_transcript": None,
                    "seconds": None,
                    "errors": [error_item(exc.component, exc.code, unresolved=True)],
                },
            )
        return ok(
            s.TranscribeResponse,
            {
                **payload,
                "status": "ok",
                "native_transcript": result["text"],
                "seconds": result["seconds"],
                "metadata": result.get("metadata", {}),
            },
        )

    # ---------------- translation (CPU/network) ----------------

    @app.post(
        "/v1/translate",
        response_model=s.TranslateResponse,
        responses=ERROR_RESPONSES,
        tags=["inference"],
    )
    async def translate(request: Request, body: s.TranslateRequest):
        """Native→English or English→native (Azure). English-to-English bypasses."""
        result = as_dict(
            await run(
                "translate",
                "network",
                backends.translate,
                body.text,
                body.source_language,
                body.target_language,
            )
        )
        return ok(
            s.TranslateResponse,
            {
                "request_id": rid(request),
                "text": result["text"],
                "original_text": result["original_text"],
                "source_language": result["source_language"],
                "target_language": result["target_language"],
                "bypassed": bool(result.get("metadata", {}).get("bypassed")),
                "seconds": result["seconds"],
            },
        )

    # ---------------- interpretation (GPU) ----------------

    @app.post(
        "/v1/interpret",
        response_model=s.InterpretResponse,
        responses=ERROR_RESPONSES,
        tags=["inference"],
    )
    async def interpret(request: Request, body: s.InterpretRequest):
        """Provisional Qwen structured interpretation of an English answer."""
        payload = {
            "request_id": rid(request),
            "question_id": body.question.question_id,
            "question_revision": body.question.question_revision,
        }
        try:
            result = as_dict(
                await run(
                    "interpret",
                    "gpu",
                    backends.interpret,
                    body.english_text,
                    body.question.to_context(),
                )
            )
        except InferenceFailure as exc:
            if not exc.unresolved:
                raise
            return ok(
                s.InterpretResponse,
                {
                    **payload,
                    "status": "unresolved",
                    "interpretation": None,
                    "errors": [error_item(exc.component, exc.code, unresolved=True)],
                },
            )
        unresolved = bool(result["issues"]) or any(
            item["assertion"] == "insufficient_detail"
            for item in result["fields"].values()
        )
        return ok(
            s.InterpretResponse,
            {
                **payload,
                "status": "unresolved" if unresolved else "provisional",
                "interpretation": result,
                "errors": (
                    [
                        error_item(
                            "qwen", "interpretation_requires_review", unresolved=True
                        )
                    ]
                    if unresolved
                    else []
                ),
            },
        )

    # ---------------- combined answer inference (CPU → GPU) ----------------

    @app.post(
        "/v1/answers/infer",
        response_model=s.InferAnswerResponse,
        responses=ERROR_RESPONSES,
        tags=["inference"],
    )
    async def infer_answer(request: Request, body: s.InferAnswerRequest):
        """Audio → native transcript → English → provisional interpretation.

        Never saves, confirms or advances. Stage errors return the same shape
        with a non-2xx status and preserve earlier successful stages.
        """
        if gates["gpu"].free <= 0:
            raise ServiceError(429, "gpu", "gpu_busy")  # Before any CPU work.
        started = time.perf_counter()
        audio = await run(
            "preprocess",
            "cpu",
            backends.preprocess,
            decode(body.audio_base64),
            body.content_type,
        )
        preprocessed = time.perf_counter()
        result = as_dict(
            await run(
                "infer_answer",
                "gpu",
                backends.infer_answer,
                audio,
                body.session.to_state(),
                body.question.to_context(),
            )
        )
        # Gateway-side timings: decode, and the full GPU round trip (which
        # minus the worker's own `total` is the gateway<->GPU network hop).
        gateway_timing = {
            "gateway_preprocess": preprocessed - started,
            "gateway_gpu_call": time.perf_counter() - preprocessed,
        }
        unresolved = result["status"] == "unresolved"
        errors = [
            error_item(item["component"], item["code"], unresolved=unresolved)
            for item in result.get("errors", ())
        ]
        status = 200
        if result["status"] == "error":
            status = inference_status(errors[0]["code"]) if errors else 502
        latencies = {**result.get("latencies", {}), **gateway_timing}
        confirmation = None
        if body.confirmation and result.get("interpretation"):
            started = time.perf_counter()
            confirmation = await prepare_confirmation(
                body.confirmation, result, body.session.language
            )
            latencies["confirmation"] = time.perf_counter() - started
        return ok(
            s.InferAnswerResponse,
            {
                "status": result["status"],
                "request_id": rid(request),
                "session_id": result["session_id"],
                "language": result["language"],
                "language_revision": result["language_revision"],
                "question_id": result["question_id"],
                "question_revision": body.question.question_revision,
                "native_transcript": result.get("native_transcript"),
                "english_translation": result.get("english_translation"),
                "interpretation": result.get("interpretation"),
                "latencies": latencies,
                "metadata": result.get("metadata", {}),
                "errors": errors,
                "confirmation": confirmation,
            },
            status,
        )

    async def prepare_confirmation(spec, result, language):
        """Input: R1's confirmation spec + inference result + language | Action:
        fill and back-translate the sentence | Output: dict or None.

        Best effort: any failure returns None and R1 translates as before.
        """
        if language == "en":
            return None
        english = prepare_english(
            spec.model_dump(),
            result["interpretation"]["fields"],
            result.get("english_translation"),
            result.get("native_transcript"),
        )
        if english is None:
            return None
        try:
            translated = as_dict(
                await run(
                    "translate", "network", backends.translate, english, "en", language
                )
            )
        except (ServiceError, InferenceFailure):
            return None
        return {"english": english, "text": translated["text"], "language": language}

    # ---------------- text to speech (CPU/network) ----------------

    @app.post(
        "/v1/tts",
        response_class=Response,
        responses={
            200: {
                "description": "MP3 audio (audio/mpeg); metadata in X-TTS-* headers",
                "content": {
                    "audio/mpeg": {"schema": {"type": "string", "format": "binary"}}
                },
            },
            **ERROR_RESPONSES,
        },
        tags=["speech"],
    )
    async def tts(request: Request, body: s.TtsRequest):
        """Speak server-approved native text. Failure → keep displayed text."""
        try:
            spoken = await run(
                "tts",
                "network",
                backends.synthesize,
                body.text,
                body.language,
                body.kind,
                body.prompt_id,
            )
        except (ServiceError, InferenceFailure) as exc:
            return _json_error(rid(request), from_exception(exc), "display_text")
        return Response(
            spoken.audio,
            media_type=spoken.content_type,
            headers={
                "X-TTS-Voice": spoken.voice,
                "X-TTS-Locale": spoken.locale,
                "X-TTS-Language": spoken.language,
                "X-TTS-Kind": spoken.kind,
                "X-TTS-Cached": "true" if spoken.cached else "false",
                "X-TTS-Seconds": f"{spoken.seconds:.3f}",
            },
        )

    return app


def openapi_document(app):
    """Input: service app | Action: add bearer security | Output: OpenAPI dict."""
    document = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    document["servers"] = [{"url": DEPLOYED_URL}]
    document.setdefault("components", {})["securitySchemes"] = {
        "bearerAuth": {"type": "http", "scheme": "bearer"}
    }
    document["security"] = [{"bearerAuth": []}]
    for path, item in document["paths"].items():
        for operation in item.values():
            if path in PUBLIC_PATHS:
                operation["security"] = []
            operation.setdefault("parameters", []).append(
                {
                    "name": "X-Request-ID",
                    "in": "header",
                    "required": False,
                    "schema": {"type": "string", "pattern": REQUEST_ID.pattern},
                    "description": "Echoed; generated when absent or invalid.",
                }
            )
    return document


def openapi_json(app):
    return json.dumps(openapi_document(app), indent=2, ensure_ascii=False) + "\n"
