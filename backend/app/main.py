"""HTTP routes (R1-04/05). Model, TTS and summary services are injected.

R2-07 passes the real services to create_app(); without them the matching
routes answer 503 while manual language selection and skip/stop still work.
"""

import logging
import os
import secrets
import threading
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, Form, Header, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import ai, demo
from app.audio import AudioError, AudioPreprocessor
from app.inference.tts import AzureTtsAdapter
from app.inference.types import InferenceFailure
from app.intake import intake_survey
from app.language_id import (
    InvalidLanguage,
    LanguageConflict,
    LanguageIdUnavailable,
    SessionLanguageService,
)
from app.postgres_store import PostgresStore
from app.repository import SqliteStore
from app.review import build_review
from app.service.client import AiServiceClient
from app.sessions import ApiError, Engine
from app.staff import interview_page, review_version, staff_review
from app.summary import make_summarizer
from app.survey import load_survey

MAX_AUDIO_BYTES = 3_000_000
MAX_BODY_BYTES = MAX_AUDIO_BYTES + 64_000  # Multipart overhead.

RequestId = Annotated[str, Field(min_length=1, max_length=128)]


class CreateSession(BaseModel):
    survey_id: str
    consent: Literal[True]
    survey_version: str | None = None


class ConfirmLanguage(BaseModel):
    language: str
    expected_language_revision: int | None = None
    source: Literal["detected", "manual"] = "detected"


class RespondentChoice(BaseModel):
    respondent: Literal["patient", "helper"]
    language_revision: Annotated[int, Field(ge=1, strict=True)]


class PainEntry(BaseModel):
    question_revision: Annotated[int, Field(ge=1, strict=True)]
    request_id: RequestId
    regions: Annotated[list[str], Field(max_length=41)]
    location_unknown: Annotated[bool, Field(strict=True)]
    severity: Annotated[int, Field(ge=0, le=10, strict=True)] | None
    severity_unknown: Annotated[bool, Field(strict=True)]


class Decision(BaseModel):
    revision: int
    request_id: RequestId
    action: str


class QuestionDecision(BaseModel):
    question_revision: int
    request_id: RequestId
    action: str


class Bedside(BaseModel):
    question: str


class TypedAnswer(BaseModel):
    question_revision: Annotated[int, Field(ge=0, strict=True)]
    request_id: RequestId
    native_text: Annotated[str, Field(min_length=1, max_length=4000)]


class Correction(BaseModel):
    revision: int
    request_id: RequestId
    native_text: Annotated[str, Field(max_length=4000)] | None = None
    structured_correction: dict[str, dict] | None = None


class Verification(BaseModel):
    expected_review_version: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = (
        None
    )
    status: Literal["verified", "needs_correction"]
    reviewer: Annotated[str, Field(min_length=1, max_length=80)]
    note: Annotated[str, Field(max_length=1000)] = ""


class HelperAccount(BaseModel):
    request_id: RequestId
    relationship: Annotated[str, Field(min_length=1, max_length=80)]
    source_kind: Literal["personal_knowledge", "observation"]
    source_language: Literal["en", "zh", "ms", "ta", "bn", "tl", "id"]
    native_text: Annotated[str, Field(min_length=1, max_length=4000)]
    disputed: bool = False


class BodyLimit:
    """Reject oversized bodies while streaming, before they are buffered."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        too_large = JSONResponse({"error": "request_too_large"}, 413)
        length = dict(scope["headers"]).get(b"content-length", b"0")
        if not length.isdigit() or int(length) > MAX_BODY_BYTES:
            return await too_large(scope, receive, send)
        chunks, total, more = [], 0, True
        while more:
            message = await receive()
            if message["type"] != "http.request":
                return
            chunks.append(message.get("body", b""))
            total += len(chunks[-1])
            more = message.get("more_body", False)
            if total > MAX_BODY_BYTES:
                return await too_large(scope, receive, send)
        body = [{"type": "http.request", "body": b"".join(chunks), "more_body": False}]

        async def replay():
            return body.pop() if body else await receive()

        await self.app(scope, replay, send)


def _same(given, expected):
    return secrets.compare_digest((given or "").encode(), expected.encode())


def create_app(
    *,
    inference=None,
    identifier=None,
    preprocessor=None,
    tts=None,
    summarizer=None,
    helper_translator=None,
    store=None,
    survey=None,
):
    app = FastAPI(title="Voice Survey API")
    app.add_middleware(BodyLimit)
    base_survey = survey or load_survey()
    engine = Engine(
        base_survey,
        store,
        inference,
        intake=intake_survey(base_survey) if survey is None else None,
    )
    if summarizer is None:

        def summarizer(session):
            return make_summarizer(engine.survey_for(session))(session)

    preprocessor = preprocessor or AudioPreprocessor()
    tts = tts or AzureTtsAdapter()
    languages = SessionLanguageService(preprocessor, identifier, engine)

    def error(status, code):
        return JSONResponse({"error": code}, status)

    app.add_exception_handler(ApiError, lambda _, e: error(e.status, e.code))
    app.add_exception_handler(AudioError, lambda _, e: error(e.http_status, e.code))
    app.add_exception_handler(LanguageConflict, lambda _, e: error(409, str(e)))
    app.add_exception_handler(InvalidLanguage, lambda _, e: error(422, str(e)))
    app.add_exception_handler(LanguageIdUnavailable, lambda _, e: error(503, str(e)))
    app.add_exception_handler(InferenceFailure, lambda _, e: error(503, e.code))

    # --- authorisation ---

    def proxy(x_backend_secret: Annotated[str | None, Header()] = None):
        expected = os.environ.get("BACKEND_SHARED_SECRET")
        if not expected:  # Fail closed unless local development opts out.
            if os.environ.get("ALLOW_NO_PROXY_SECRET") == "1":
                return
            raise ApiError(503, "backend_secret_not_configured")
        if not _same(x_backend_secret, expected):
            raise ApiError(401, "unauthorized")

    def bearer(authorization):
        scheme, _, token = (authorization or "").partition(" ")
        return token if scheme.lower() == "bearer" else ""

    def patient(
        session_id: str,
        _: Annotated[None, Depends(proxy)],
        authorization: Annotated[str | None, Header()] = None,
    ):
        engine.authorize(session_id, bearer(authorization))
        return session_id

    def admin(
        _: Annotated[None, Depends(proxy)],
        authorization: Annotated[str | None, Header()] = None,
    ):
        expected = os.environ.get("ADMIN_TOKEN")
        if not expected:
            raise ApiError(503, "admin_not_configured")
        if not _same(bearer(authorization), expected):
            raise ApiError(401, "unauthorized")

    Patient = Annotated[str, Depends(patient)]

    def warm_gpu(language_id=False):
        """Input: also preload language ID? | Action: background warm-up ping |
        Output: None.

        Fired on patient activity so the next answer rarely meets a cold GPU.
        """
        if soon := getattr(inference, "warm_soon", None):
            soon(language_id=language_id)
        elif warm := getattr(inference, "warm", None):
            threading.Thread(target=warm, daemon=True).start()

    # --- routes (sync handlers run in FastAPI's threadpool) ---

    @app.get("/health")
    def health() -> dict[str, str]:
        """Report that the API process is responding."""
        return {"status": "ok"}

    @app.post("/sessions", dependencies=[Depends(proxy)])
    def create_session(body: CreateSession):
        session = engine.create_session(body.survey_id, body.survey_version)
        # Start the gateway, language-ID model and GPU while the patient reads
        # the first screen, so detection and the first answer avoid cold starts.
        warm_gpu(language_id=True)
        return session

    @app.get("/sessions/{session_id}")
    def get_session(session_id: Patient):
        return engine.view(session_id)

    @app.get("/sessions/{session_id}/review")
    def review_session(session_id: Patient, response: Response):
        response.headers["Cache-Control"] = "no-store"
        with engine.store.transaction(session_id) as session:
            return build_review(session, engine.survey_for(session))

    @app.post("/sessions/{session_id}/detect-language")
    def detect_language(session_id: Patient, audio: Annotated[UploadFile, File()]):
        if identifier is None:
            raise ApiError(503, "language_detection_unavailable")
        data = audio.file.read(MAX_AUDIO_BYTES + 1)
        result = languages.detect_language(session_id, data, audio.content_type)
        if os.environ.get("LANGUAGE_DIAGNOSTICS") == "1":
            # Opt-in local debugging only: no audio, transcript or session token.
            logging.getLogger("uvicorn.error").info(
                "Language detection: language=%s score=%.4f supported=%s manual=%s",
                result["language"],
                result["score"],
                result["supported"],
                result["needs_manual_selection"],
            )
        return result

    @app.post("/sessions/{session_id}/confirm-language")
    def confirm_language(session_id: Patient, body: ConfirmLanguage):
        state = languages.confirm_language(
            session_id,
            body.language,
            expected_language_revision=body.expected_language_revision,
            source=body.source,
        )
        warm_gpu()
        return {
            "language": state.language,
            "language_revision": state.revision,
            "question": engine.view(session_id)["question"],
        }

    @app.post("/sessions/{session_id}/respondent")
    def select_respondent(session_id: Patient, body: RespondentChoice):
        engine.select_respondent(session_id, body.respondent, body.language_revision)
        return engine.view(session_id)

    @app.post("/sessions/{session_id}/pain")
    def submit_pain(session_id: Patient, body: PainEntry):
        return engine.submit_pain(
            session_id,
            body.question_revision,
            body.request_id,
            body.model_dump(exclude={"question_revision", "request_id"}),
        )

    @app.post("/sessions/{session_id}/answers")
    def answer(
        session_id: Patient,
        audio: Annotated[UploadFile, File()],
        question_id: Annotated[str, Form()],
        request_id: Annotated[str, Form(min_length=1, max_length=128)],
        pending_id: Annotated[str | None, Form()] = None,
        revision: Annotated[int | None, Form()] = None,
        entered_by: Annotated[Literal["patient", "helper"] | None, Form()] = None,
        relationship: Annotated[str | None, Form(min_length=1, max_length=80)] = None,
    ):
        if (entered_by == "helper") != bool(relationship):
            raise ApiError(422, "invalid_contributor_relationship")
        contributor = (
            {
                "source": "patient",
                "entered_by": entered_by,
                "relationship": relationship,
            }
            if entered_by
            else None
        )
        return engine.submit_audio(
            session_id,
            question_id,
            request_id,
            audio.file.read(MAX_AUDIO_BYTES + 1),
            audio.content_type,
            preprocessor,
            pending_id,
            revision,
            contributor,
        )

    @app.post("/sessions/{session_id}/questions/{question_id}/accounts")
    def helper_account(session_id: Patient, question_id: str, body: HelperAccount):
        return engine.add_helper_account(
            session_id,
            question_id,
            body.request_id,
            body.model_dump(exclude={"request_id"}),
            helper_translator,
        )

    @app.post("/sessions/{session_id}/answers/{pending_id}/confirm")
    def decide(session_id: Patient, pending_id: str, body: Decision):
        return engine.decide(
            session_id, pending_id, body.revision, body.request_id, body.action
        )

    @app.post("/sessions/{session_id}/answers/{pending_id}/corrections")
    def correct(session_id: Patient, pending_id: str, body: Correction):
        return engine.correct(
            session_id,
            pending_id,
            body.revision,
            body.request_id,
            body.native_text,
            body.structured_correction,
        )

    @app.post("/sessions/{session_id}/questions/{question_id}/text")
    def typed_answer(session_id: Patient, question_id: str, body: TypedAnswer):
        """Input: typed answer | Action: interpret it like speech | Output: draft."""
        return engine.submit_text(
            session_id,
            question_id,
            body.question_revision,
            body.request_id,
            body.native_text,
        )

    @app.post("/sessions/{session_id}/questions/{question_id}/decision")
    def decide_question(session_id: Patient, question_id: str, body: QuestionDecision):
        return engine.decide_question(
            session_id,
            question_id,
            body.question_revision,
            body.request_id,
            body.action,
        )

    @app.post("/sessions/{session_id}/bedside")
    def bedside(session_id: Patient, body: Bedside):
        return engine.bedside(session_id, body.question)

    @app.post("/sessions/{session_id}/stop")
    def stop(session_id: Patient):
        return engine.stop(session_id)

    @app.get("/sessions/{session_id}/prompts/{prompt_id}/audio")
    def prompt_audio(session_id: Patient, prompt_id: str):
        # Only server-stored prompt text is ever spoken.
        with engine.store.transaction(session_id) as s:
            prompt = s.prompts.get(prompt_id)
        if prompt is None:
            raise ApiError(404, "prompt_not_found")
        # A prompt is fetched right before the patient answers (and is now
        # prefetched after every reply), so this keeps the GPU resident.
        warm_gpu()
        speech = tts.synthesize(
            prompt["text"],
            prompt["language"],
            prompt["kind"],
            prompt_id=prompt.get("cache_key"),
        )
        return Response(
            speech.audio,
            media_type=speech.content_type,
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/sessions/{session_id}/summary")
    def summary(session_id: Patient):
        with engine.store.transaction(session_id) as s:
            if s.status != "complete":
                raise ApiError(409, "session_not_complete")
        return {"status": "ok", "summary_en": summarizer(s), "method": "template"}

    @app.get("/admin/interviews", dependencies=[Depends(admin)])
    def interviews(
        response: Response,
        offset: int = 0,
        limit: int = 20,
        attention_only: bool = False,
    ):
        response.headers["Cache-Control"] = "no-store"
        return interview_page(
            engine.store,
            engine.survey_for,
            max(0, offset),
            max(1, min(limit, 100)),
            attention_only,
        )

    @app.get("/admin/sessions/{session_id}/review", dependencies=[Depends(admin)])
    def review_interview(session_id: str, response: Response):
        response.headers["Cache-Control"] = "no-store"
        with engine.store.transaction(session_id) as session:
            return staff_review(session, engine.survey_for(session))

    @app.get("/admin/responses", dependencies=[Depends(admin)])
    def responses(offset: int = 0, limit: int = 20):
        offset, limit = max(offset, 0), min(max(limit, 1), 100)
        hidden = {"token_hash", "requests", "prompts"}
        return {
            "offset": offset,
            "responses": [
                {
                    **{k: v for k, v in asdict(s).items() if k not in hidden},
                    "summary_en": summarizer(s),
                }
                for s in engine.store.page(offset, limit)
            ],
        }

    @app.post(
        "/admin/sessions/{session_id}/answers/{question_id}/verification",
        dependencies=[Depends(admin)],
    )
    def verify(session_id: str, question_id: str, body: Verification):
        # Recorded beside the patient's answer; it never edits that answer.
        with engine.store.transaction(session_id) as s:
            record = s.answers.get(question_id)
            if record is None:
                raise ApiError(404, "answer_not_found")
            if (
                body.expected_review_version
                and body.expected_review_version != review_version(s, question_id)
            ):
                raise ApiError(409, "stale_review")
            if body.status == "verified" and record["status"] != "patient_confirmed":
                raise ApiError(409, "answer_not_confirmed")
            if record.get("paramedic_reviewed_at"):
                record.setdefault("paramedic_prior_decisions", []).append(
                    {
                        "status": record.get("paramedic_verification_status"),
                        "reviewer": record.get("paramedic_reviewer"),
                        "note": record.get("paramedic_note"),
                        "reviewed_at": record["paramedic_reviewed_at"],
                    }
                )
            record["paramedic_verification_status"] = body.status
            record["paramedic_reviewer"] = body.reviewer
            record["paramedic_note"] = body.note
            record["paramedic_reviewed_at"] = datetime.now(UTC).isoformat()
        return {"status": body.status}

    return app


def _load_env_files():
    """Read AI_SERVICE_*/DEMO_MODE from backend/.env.local or .env, never overriding
    variables already set. FastAPI does not otherwise load env files."""
    backend = Path(__file__).resolve().parent.parent
    for path in (
        backend / ".env.local",
        backend / ".env",
        backend.parent / ".env.local",
    ):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            key, value = key.strip(), value.strip().strip("\"'")
            if sep and key in {"AI_SERVICE_TOKEN", "AI_SERVICE_URL", "DEMO_MODE"}:
                os.environ.setdefault(key, value)


def _from_environment():
    _load_env_files()
    if os.environ.get("DEMO_MODE") == "1":
        options = demo.services()
    elif os.environ.get("AI_SERVICE_TOKEN"):
        options = ai.services(AiServiceClient())  # Also reads AI_SERVICE_URL.
    else:
        options = {}
    mode = (
        "DEMO (answers simulated)"
        if os.environ.get("DEMO_MODE") == "1"
        else "REAL AI"
        if os.environ.get("AI_SERVICE_TOKEN")
        else "NO AI CONFIGURED (set AI_SERVICE_TOKEN in backend/.env.local)"
    )
    logging.getLogger("uvicorn.error").warning("Lantern backend mode: %s", mode)
    if dsn := os.environ.get("SUPABASE_DB_URL"):
        options["store"] = PostgresStore(dsn)
    elif path := os.environ.get("SURVEY_DB"):
        options["store"] = SqliteStore(path)
    return create_app(**options)


app = _from_environment()
