"""One error vocabulary for the internal AI service: HTTP status, retryability.

Adapters raise AudioError, LanguageIdUnavailable or InferenceFailure with stable
codes. This module maps them to a single envelope without provider bodies,
tracebacks or patient text.
"""

from app.audio import AudioError
from app.inference.types import InferenceFailure
from app.language_id import LanguageIdUnavailable

RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})
# Fixing these needs an operator or a different request, not a retry.
NON_RETRYABLE_CODES = frozenset(
    {
        "tts_authentication_failed",
        "tts_configuration_error",
        "translator_configuration_error",
        "service_auth_not_configured",
        "verified_cached_models_required",
    }
)
CLIENT_INPUT_CODES = frozenset(
    {
        "unsupported_language",
        "tts_unsupported_language",
        "tts_empty_text",
        "tts_text_too_long",
        "tts_unsupported_message_kind",
        "empty_translation_input",
        "translation_input_too_long",
        "english_pivot_required",
        "confirmed_language_required",
        "preprocessed_audio_required",
        "invalid_english_input",
    }
)


class ServiceError(Exception):
    """Input: status/component/code | Action: carry a safe error | Output: envelope."""

    def __init__(self, status, component, code, *, retryable=None, fields=None):
        super().__init__(code)
        self.status = status
        self.component = component
        self.code = code
        self.retryable = (
            retryable if retryable is not None else is_retryable(status, code)
        )
        self.fields = fields

    def detail(self):
        return {
            "component": self.component,
            "code": self.code,
            "retryable": self.retryable,
            "fields": list(self.fields or ()),
        }


def is_retryable(status, code):
    """Input: HTTP status, code | Action: policy lookup | Output: bool."""
    return status in RETRYABLE_STATUSES and code not in NON_RETRYABLE_CODES


def inference_status(code):
    """Input: InferenceFailure code | Action: classify | Output: HTTP status."""
    if code in CLIENT_INPUT_CODES:
        return 422
    if code.endswith("_busy") or code == "busy":
        return 429
    if "timeout" in code:
        return 504
    if any(
        marker in code
        for marker in ("configuration", "unavailable", "startup", "worker_failed")
    ) or code in {"verified_cached_models_required", "runtime_already_started"}:
        return 503
    return 502  # Upstream model/provider failure; body never forwarded.


def from_exception(exc):
    """Input: adapter exception | Action: map safely | Output: ServiceError or None.

    Unresolved InferenceFailures are not errors at the service level; callers
    turn them into status="unresolved" responses instead.
    """
    if isinstance(exc, ServiceError):
        return exc
    if isinstance(exc, AudioError):
        return ServiceError(exc.http_status, "audio", exc.code)
    if isinstance(exc, LanguageIdUnavailable):
        code = str(exc) or "language_id_unavailable"
        return ServiceError(503, "language_id", code)
    if isinstance(exc, InferenceFailure):
        return ServiceError(inference_status(exc.code), exc.component, exc.code)
    return None


def error_item(component, code, *, unresolved=False):
    """Input: component/code | Action: add retryability | Output: error dict.

    Unresolved outcomes (e.g. empty transcript) repeat for the same input, so
    they are never transport-retryable; the patient re-records or corrects.
    """
    return {
        "component": component,
        "code": code,
        "retryable": (not unresolved) and is_retryable(inference_status(code), code),
        "fields": [],
    }
