"""DEMO_MODE stand-ins so the full loop runs without GPU, Azure or FFmpeg.

Voice is never analysed: recorded answers become a fixed, obviously fake string.
Typed corrections are kept as typed.
"""

from types import SimpleNamespace

from app.inference.types import InferenceFailure, InterpretationResult, PipelineResult
from app.language_id import LanguageDetection

FAKE = "Demo answer, not from your voice"
MISSING = {"value": None, "evidence": "", "assertion": "insufficient_detail"}


def _interpret(text, question, role=None):
    # Fill one field: the matching role if there is one, else the first.
    target = next((f for f in question.fields if f.role == role), question.fields[0])
    fields = {f.name: dict(MISSING) for f in question.fields}
    fields[target.name] = {"value": text, "evidence": text, "assertion": "present"}
    return InterpretationResult(fields, {"explicit": False, "evidence": ""}, (), 0)


class DemoTranslator:
    def to_english(self, text, language):
        return SimpleNamespace(text=text)

    def to_native(self, text, language):
        # No translation here, so the text stays labelled as English.
        raise InferenceFailure("translator", "demo_has_no_translation")


class DemoInference:
    translator = DemoTranslator()
    qwen = SimpleNamespace(
        interpret=lambda text, question: _interpret(text, question, "medication_name")
    )

    def process(self, audio, session, question):
        return PipelineResult(
            "provisional",
            session.session_id,
            session.revision,
            question.question_id,
            session.language,
            FAKE,
            FAKE,
            _interpret(FAKE, question),
        )


class DemoPreprocessor:
    def normalize(self, data, content_type=None):
        if not data:
            raise InferenceFailure("audio", "empty_audio")
        return data


class DemoIdentifier:
    def detect(self, audio):
        return LanguageDetection("en", 0.0, True, False, "demo")


class DemoTts:
    def synthesize(self, *args, **kwargs):
        raise InferenceFailure("tts", "demo_has_no_audio")


def services():
    return {
        "inference": DemoInference(),
        "preprocessor": DemoPreprocessor(),
        "identifier": DemoIdentifier(),
        "tts": DemoTts(),
    }
