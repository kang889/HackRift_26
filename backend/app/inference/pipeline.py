"""Three-stage provisional inference; session/confirmation/persistence stay with R1."""

import time

from app.inference.types import InferenceFailure, PipelineResult
from app.language_id import SUPPORTED_LANGUAGES


class ProvisionalInferenceService:
    def __init__(self, whisper, translator, qwen):
        self.whisper, self.translator, self.qwen = whisper, translator, qwen

    def process(self, audio, session, question):
        started = time.perf_counter()
        native = english = interpretation = None
        latencies, metadata = {}, {}
        status, errors = "provisional", ()
        component = "session"
        stage_started = started
        try:
            if session.language not in SUPPORTED_LANGUAGES or session.revision < 1:
                raise InferenceFailure("session", "confirmed_language_required")
            for component in ("whisper", "translator", "qwen"):
                stage_started = time.perf_counter()
                if component == "whisper":
                    result = self.whisper.transcribe(audio, session.language)
                    native = result.text
                elif component == "translator":
                    result = self.translator.to_english(native, session.language)
                    english = result.text
                else:
                    result = self.qwen.interpret(english, question)
                    interpretation = result
                latencies[component] = result.seconds
                metadata[component] = result.metadata
            if interpretation.issues or any(
                item["assertion"] == "insufficient_detail"
                for item in interpretation.fields.values()
            ):
                status = "unresolved"
                errors = (
                    {"component": "qwen", "code": "interpretation_requires_review"},
                )
        except InferenceFailure as exc:
            latencies[component] = time.perf_counter() - stage_started
            status = "unresolved" if exc.unresolved else "error"
            errors = ({"component": exc.component, "code": exc.code},)
        except Exception:
            latencies[component] = time.perf_counter() - stage_started
            status = "error"
            errors = ({"component": component, "code": "inference_service_failed"},)
        latencies["total"] = time.perf_counter() - started
        return PipelineResult(
            status,
            session.session_id,
            session.revision,
            question.question_id,
            session.language,
            native,
            english,
            interpretation,
            latencies,
            metadata,
            errors,
        )
