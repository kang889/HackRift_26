"""Internal AI service request/response schemas (v1); not R1's public API.

Questionnaire definitions, confirmed languages and expected fields arrive as
inputs; nothing questionnaire-specific is hardcoded here. Every interpretation
response is provisional and carries never-confirmed flags.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.inference.types import ExpectedField, QuestionContext
from app.language_id import SUPPORTED_LANGUAGES, SessionLanguageState

API_VERSION = "v1"
LanguageCode = Literal["en", "zh", "ms", "ta", "bn", "tl", "id"]
FieldRole = Literal[
    "text",
    "medication_class",
    "medication_name",
    "dose",
    "frequency",
    "boolean",
    "allergen",
    "reaction",
]
Assertion = Literal["present", "absent", "unknown", "declined", "insufficient_detail"]
MessageKind = Literal["questionnaire", "confirmation", "clarification"]
Identifier = Annotated[
    str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$", max_length=128)
]
# 3,000,000 audio bytes encode to 4,000,000 base64 characters; the audio
# preprocessor enforces the byte limit with a stable 413 code.
AUDIO_BASE64_MAX = 4_000_100
SERVICE_LANGUAGES = list(SUPPORTED_LANGUAGES)  # Single source: app.language_id.


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------- shared inputs ----------


class AudioInput(Strict):
    audio_base64: str = Field(
        min_length=1,
        max_length=AUDIO_BASE64_MAX,
        description="Base64 of the original browser recording (≤3,000,000 bytes).",
    )
    content_type: str | None = Field(
        default=None,
        max_length=100,
        description="Declared MIME, e.g. audio/webm;codecs=opus. Must agree with "
        "the actual container; omitted or application/octet-stream uses detection.",
    )


class SessionContext(Strict):
    """R1's confirmed session language; echoed back so R1 can detect staleness."""

    session_id: Identifier
    language: LanguageCode
    language_revision: int = Field(
        ge=1, description="Confirmed language revision from R1's session store."
    )
    language_source: Literal["detected", "manual"] | None = None

    def to_state(self):
        return SessionLanguageState(
            self.session_id, self.language, self.language_revision, self.language_source
        )


class ExpectedFieldModel(Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    description: str = Field(min_length=1, max_length=256)
    role: FieldRole = "text"


class QuestionDefinition(Strict):
    """Supplied per request by R1 from R5's versioned questionnaire."""

    question_id: Identifier
    question_revision: int | None = Field(
        default=None, ge=0, description="Echoed only; R1 owns question revisions."
    )
    questionnaire_version: str | None = Field(default=None, max_length=64)
    text: str = Field(
        min_length=1,
        max_length=1000,
        description="English question wording used as interpretation context.",
    )
    fields: list[ExpectedFieldModel] = Field(min_length=1, max_length=16)

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value):
        if not value.strip():
            raise ValueError("blank question text")
        return value

    @field_validator("fields")
    @classmethod
    def _unique(cls, value):
        if len({item.name for item in value}) != len(value):
            raise ValueError("duplicate field names")
        return value

    def to_context(self):
        return QuestionContext(
            self.question_id,
            self.text,
            tuple(
                ExpectedField(item.name, item.description, item.role)
                for item in self.fields
            ),
        )


# ---------- requests ----------


class PreprocessRequest(AudioInput):
    pass


class DetectLanguageRequest(AudioInput):
    pass


class TranscribeRequest(AudioInput):
    session: SessionContext


class TranslateRequest(Strict):
    text: str = Field(min_length=1, max_length=4000)
    source_language: LanguageCode
    target_language: LanguageCode


class InterpretRequest(Strict):
    english_text: str = Field(min_length=1, max_length=4000)
    question: QuestionDefinition


class ConfirmationLabel(Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    label: str = Field(min_length=1, max_length=200)


class ConfirmationSpec(Strict):
    """R1's English confirmation wording, filled and back-translated in the same
    call. Optional; the result is provisional and R1 re-checks the sentence."""

    template: str = Field(min_length=1, max_length=1000)
    labels: list[ConfirmationLabel] = Field(min_length=1, max_length=16)
    required: list[str] = Field(
        default=[],
        max_length=16,
        description="Skip when any is unsatisfied (R1 asks a clarification).",
    )

    @field_validator("template")
    @classmethod
    def _has_answer(cls, value):
        if "{answer}" not in value:
            raise ValueError("template must contain {answer}")
        return value


class InferAnswerRequest(AudioInput):
    session: SessionContext
    question: QuestionDefinition
    confirmation: ConfirmationSpec | None = None


class TtsRequest(Strict):
    text: str = Field(
        min_length=1,
        max_length=1000,
        description="Server-approved native-language text only; never raw patient "
        "speech or history.",
    )
    language: LanguageCode
    kind: MessageKind = "questionnaire"
    prompt_id: Identifier | None = Field(
        default=None,
        description="Stable reviewed prompt ID. Enables caching for kind="
        "questionnaire only; ignored for confirmation/clarification.",
    )


# ---------- responses ----------


class ErrorDetail(Strict):
    component: str
    code: str
    retryable: bool
    fields: list[str] = Field(
        default_factory=list,
        description="Invalid request locations (never values) for invalid_request.",
    )


class ErrorResponse(Strict):
    status: Literal["error"] = "error"
    request_id: str
    error: ErrorDetail
    fallback: Literal["display_text"] | None = Field(
        default=None,
        description="TTS only: keep showing the text; no fabricated audio.",
    )


class HealthResponse(Strict):
    status: Literal["ok"] = "ok"
    service: str
    api_version: str


class ComponentState(Strict):
    state: str
    detail: str | None = None
    metadata: dict[str, Any] | None = None


class ReadinessResponse(Strict):
    status: Literal["ready", "degraded"]
    request_id: str
    api_version: str
    supported_languages: list[LanguageCode]
    components: dict[str, ComponentState]


class AudioInfo(Strict):
    duration_seconds: float
    rms_dbfs: float
    sample_rate: Literal[16000] = 16000
    channels: Literal[1] = 1
    format: Literal["pcm_s16le_wav"] = "pcm_s16le_wav"


class PreprocessResponse(Strict):
    status: Literal["ok"] = "ok"
    request_id: str
    audio: AudioInfo


class LanguageDetection(Strict):
    language: LanguageCode | None
    score: float = Field(description="Uncalibrated top-label score.")
    supported: bool
    needs_manual_selection: bool
    detected_label: str
    needs_confirmation: Literal[True] = True
    runner_up_score: float | None = None
    score_margin: float | None = None
    speech_seconds: float | None = None
    selection_ms: float | None = None
    classifier_ms: float | None = None
    model_load_ms: float | None = None
    preprocess_ms: float | None = None


class DetectLanguageResponse(Strict):
    status: Literal["ok"] = "ok"
    request_id: str
    audio: AudioInfo
    detection: LanguageDetection
    persisted: Literal[False] = Field(
        default=False,
        description="Detection never persists or confirms a language.",
    )


class TranscribeResponse(Strict):
    status: Literal["ok", "unresolved"]
    request_id: str
    session: SessionContext
    native_transcript: str | None
    seconds: float | None
    metadata: dict[str, Any] = {}
    errors: list[ErrorDetail] = []


class TranslateResponse(Strict):
    status: Literal["ok"] = "ok"
    request_id: str
    text: str
    original_text: str
    source_language: LanguageCode
    target_language: LanguageCode
    bypassed: bool
    seconds: float
    provisional: Literal[True] = Field(
        default=True,
        description="Machine translation; back-translation is not verification.",
    )


class FieldValue(Strict):
    value: str | None
    evidence: str
    assertion: Assertion


class Uncertainty(Strict):
    explicit: bool
    evidence: str


class Interpretation(Strict):
    fields: dict[str, FieldValue]
    uncertainty: Uncertainty
    issues: list[str]
    seconds: float
    metadata: dict[str, Any] = {}
    provisional: Literal[True] = True


class ConfirmationFlags(Strict):
    requires_confirmation: Literal[True] = True
    patient_confirmed: Literal[False] = False
    accepted_record: Literal[False] = False


class InterpretResponse(ConfirmationFlags):
    status: Literal["provisional", "unresolved"]
    request_id: str
    question_id: str
    question_revision: int | None = None
    interpretation: Interpretation | None
    errors: list[ErrorDetail] = []


class PreparedConfirmation(Strict):
    english: str
    text: str = Field(description="Machine back-translation; still provisional.")
    language: LanguageCode


class InferAnswerResponse(ConfirmationFlags):
    status: Literal["provisional", "unresolved", "error"]
    request_id: str
    session_id: str
    language: LanguageCode
    language_revision: int
    question_id: str
    question_revision: int | None = None
    native_transcript: str | None
    english_translation: str | None
    interpretation: Interpretation | None
    latencies: dict[str, float]
    metadata: dict[str, Any] = {}
    errors: list[ErrorDetail] = []
    confirmation: PreparedConfirmation | None = None
