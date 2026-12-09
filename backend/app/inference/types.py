"""Internal adapter types, independent of shared frontend-facing contracts."""

import re
from dataclasses import dataclass, field

DEFAULT_QWEN_MODEL = "qwen3-4b-instruct-2507-q8_0"


class InferenceFailure(RuntimeError):
    def __init__(self, component, code, *, unresolved=False):
        super().__init__(code)  # Never expose provider exception bodies or secrets.
        self.component = component
        self.code = code
        self.unresolved = unresolved


@dataclass(frozen=True)
class ExpectedField:
    name: str
    description: str
    role: str = "text"

    def __post_init__(self):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", self.name):
            raise ValueError("Invalid expected field name")
        if not self.description.strip() or len(self.description) > 256:
            raise ValueError("Field description required, maximum 256 characters")
        if self.role not in {
            "text",
            "medication_class",
            "medication_name",
            "dose",
            "frequency",
            "boolean",
            "allergen",
            "reaction",
        }:
            raise ValueError("Unsupported field role")


@dataclass(frozen=True)
class QuestionContext:
    question_id: str
    text: str
    fields: tuple[ExpectedField, ...]

    def __post_init__(self):
        if not self.question_id or not self.text.strip() or len(self.text) > 1000:
            raise ValueError("Question ID and bounded current-question text required")
        if not 1 <= len(self.fields) <= 16:
            raise ValueError("One to sixteen expected fields required")
        if len({item.name for item in self.fields}) != len(self.fields):
            raise ValueError("Duplicate expected fields")


@dataclass(frozen=True)
class TextResult:
    text: str = field(repr=False)
    seconds: float
    metadata: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class TranslationResult(TextResult):
    original_text: str = field(default="", repr=False)
    source_language: str = "en"
    target_language: str = "en"


@dataclass(frozen=True)
class InterpretationResult:
    fields: dict = field(repr=False)
    uncertainty: dict = field(repr=False)
    issues: tuple[str, ...]
    seconds: float
    metadata: dict = field(default_factory=dict, repr=False)

    provisional: bool = field(default=True, init=False)


@dataclass(frozen=True)
class PipelineResult:
    status: str
    session_id: str
    language_revision: int
    question_id: str
    language: str | None
    native_transcript: str | None = field(default=None, repr=False)
    english_translation: str | None = field(default=None, repr=False)
    interpretation: InterpretationResult | None = field(default=None, repr=False)
    latencies: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict, repr=False)
    errors: tuple[dict, ...] = ()
    # Optional service-side back-translation of R1's confirmation sentence:
    # {"english", "text", "language"}. Still provisional; R1 checks it matches.
    confirmation: dict | None = field(default=None, repr=False)

    requires_confirmation: bool = field(default=True, init=False)
    patient_confirmed: bool = field(default=False, init=False)
    accepted_record: bool = field(default=False, init=False)
