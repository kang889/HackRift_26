"""Questionnaire loading and deterministic completeness rules (R1-02/R1-03).

R5 owns the JSON content; this module only enforces it. No LLM decides what
is missing, what to ask next or whether to advance.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from app.inference.types import ExpectedField, QuestionContext

DEFAULT_SURVEY = Path(__file__).resolve().parent.parent / "config" / "survey.json"
# Explicit unknown/declined/absent are answers: never re-ask for them.
SATISFIED = {"present", "absent", "unknown", "declined"}
REQUIRED_MESSAGES = ("confirm", "retry", "rejected", "complete", "stopped")


def unsatisfied(fields: dict, names) -> list[str]:
    """Input: interpreted fields + required names | Action: completeness rule |
    Output: names still missing (in the given order)."""
    out = []
    for name in names:
        item = fields.get(name) or {}
        assertion = item.get("assertion")
        if assertion not in SATISFIED or (
            assertion == "present" and not item.get("value")
        ):
            out.append(name)
    return out


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    description: str
    role: str
    required: bool


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    critical: bool
    text: dict
    clarification: dict
    fields: tuple[Field, ...]

    def context(self) -> QuestionContext:
        return QuestionContext(
            self.id,
            self.text["en"],
            tuple(ExpectedField(f.name, f.description, f.role) for f in self.fields),
        )

    def missing(self, fields: dict) -> list[str]:
        return unsatisfied(fields, [f.name for f in self.fields if f.required])


@dataclass(frozen=True)
class Survey:
    id: str
    version: str
    reviewed: bool
    questions: tuple[Question, ...]
    messages: dict
    not_asked: tuple[str, ...] = ()

    def localized(self, mapping: dict, language: str) -> tuple[str, str]:
        # Unreviewed languages fall back to English, and the reply says so.
        if language in mapping:
            return mapping[language], language
        return mapping["en"], "en"

    def message(self, key: str, language: str) -> tuple[str, str]:
        return self.localized(self.messages[key], language)


def merge_fields(base: dict, new: dict) -> tuple[dict, list[str]]:
    """Fill gaps from a clarification answer; flag, never hide, contradictions."""
    merged, issues = dict(base), []
    for name, item in new.items():
        old = merged.get(name)
        if old is None or old.get("assertion") not in SATISFIED:
            merged[name] = item
        elif item.get("assertion") in SATISFIED and (
            item.get("assertion"),
            item.get("value"),
        ) != (old.get("assertion"), old.get("value")):
            merged[name] = item
            issues.append(f"{name}:conflicting_answers")
    return merged, issues


def load_survey(path: Path = DEFAULT_SURVEY) -> Survey:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    questions = []
    for q in raw["questions"]:
        fields = tuple(
            Field(f["name"], f["label"], f["description"], f["role"], f["required"])
            for f in q["fields"]
        )
        question = Question(
            q["id"],
            q["type"],
            bool(q["critical"]),
            q["text"],
            q["clarification"],
            fields,
        )
        question.context()  # Validates field names/roles against the R2 adapter.
        if "en" not in question.text or "en" not in question.clarification:
            raise ValueError(f"Question {question.id} needs English text")
        questions.append(question)
    if not questions or len({q.id for q in questions}) != len(questions):
        raise ValueError("Survey needs unique question IDs")
    if any("en" not in raw["messages"].get(k, {}) for k in REQUIRED_MESSAGES):
        raise ValueError("Survey messages need English text")
    return Survey(
        raw["survey_id"],
        raw["version"],
        bool(raw["reviewed"]),
        tuple(questions),
        raw["messages"],
        tuple(raw.get("not_asked", ())),
    )
