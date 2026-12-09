"""Session state machine (R1-02/03/06/07). Python alone saves and advances."""

import copy
import hashlib
import json
import logging
import secrets
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace

from app.confirmation import answer_summary, fill
from app.inference.types import InferenceFailure
from app.intake import INTAKE_VERSION, PAIN_CHECK, PAIN_ID, pain_fields
from app.language_id import LanguageConflict, SessionLanguageState
from app.survey import Survey, merge_fields

ASSERTIONS = {"present", "absent", "unknown", "declined", "insufficient_detail"}
DECISIONS = {"confirm", "reject", "unsure", "skip", "decline", "unresolved"}
QUESTION_DECISIONS = {"skip", "decline", "unresolved", "none"}
# Questions where "I confirm there is none" is a valid explicit answer.
NONE_QUESTIONS = {"past_medical_history", "medications", "allergies"}
ANSWER_STATES = {
    "confirm": "patient_confirmed",
    "unsure": "unsure",
    "skip": "skipped",
    "decline": "declined",
    "unresolved": "unresolved",
}
# Fixed English questions a paramedic can ask at the bedside (Figma). Wording is
# not clinically reviewed; the patient's copy is machine translation.
BEDSIDE_QUESTIONS = {
    "chest_pain": "Are you having chest pain?",
    "breathing": "Is it hard to breathe?",
    "dizzy": "Do you feel dizzy?",
    "allergies": "Do you have any allergies?",
    "medicine": "Did you take any medicine today?",
    "move": "Can you move your arms and legs?",
}
BEDSIDE_ANSWERS = {"yes": "Yes", "no": "No", "not_sure": "Not sure"}
MAX_RETRIES = 2
MAX_REQUESTS = 200
MAX_SESSIONS = 500
PATIENT_ENTRY = {"source": "patient", "entered_by": "patient", "relationship": None}
SAVED_ACKNOWLEDGEMENT = {
    "en": "Thank you. I've saved that.",
    "zh": "谢谢，已记录。",
    "ms": "Terima kasih. Jawapan sudah disimpan.",
    "ta": "நன்றி. பதில் சேமிக்கப்பட்டது.",
    "bn": "ধন্যবাদ। উত্তরটি সংরক্ষণ করেছি।",
    "tl": "Salamat. Naitala ko na ang sagot.",
    "id": "Terima kasih. Jawabannya sudah disimpan.",
}
LANGUAGE_WELCOME = (
    "Welcome to Lantern. Choose your language, "
    "or tap the microphone and say a short phrase."
)
RESPONDENT_PROMPT = {
    "en": "Who is answering? Are you the patient, or are you helping someone else?",
    "zh": "谁在回答问题？您是患者，还是在帮助别人？",
    "ms": "Siapa yang menjawab? Adakah anda pesakit atau membantu orang lain?",
    "ta": "யார் பதிலளிக்கிறார்? நீங்கள் நோயாளியா, அல்லது மற்றொருவருக்கு உதவுகிறீர்களா?",
    "bn": "কে উত্তর দিচ্ছেন? আপনি কি রোগী, নাকি অন্য কাউকে সাহায্য করছেন?",
    "tl": "Sino ang sumasagot? Ikaw ba ang pasyente, o tumutulong ka sa ibang tao?",
    "id": "Siapa yang menjawab? Apakah Anda pasien atau sedang membantu orang lain?",
}
# Own stderr handler: Modal's ASGI runner does not configure uvicorn's loggers.
_timing_log = logging.getLogger("app.timing")
if not _timing_log.handlers:
    _timing_log.addHandler(logging.StreamHandler())
    _timing_log.setLevel(logging.INFO)
    _timing_log.propagate = False


def _log_answer_timing(started, read_done, inference_done, stages):
    """Input: perf_counter marks + remote stage seconds | Action: log | Output: None.

    Numbers only (no audio, transcript or IDs), to find where a turn's wait goes.
    remote_* are measured on the GPU worker; inference minus remote_total is
    network, gateway and audio decoding.
    """
    finished = time.perf_counter()
    remote = " ".join(
        f"remote_{name}={seconds:.3f}"
        for name, seconds in (stages or {}).items()
        if isinstance(seconds, int | float)
    )
    _timing_log.info(
        "answer_timing db_read=%.3f inference=%.3f db_write=%.3f total=%.3f %s",
        read_done - started,
        inference_done - read_done,
        finished - inference_done,
        finished - started,
        remote,
    )


class ApiError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status
        self.code = code


def _now():
    return datetime.now(UTC).isoformat()


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@dataclass
class Session:
    id: str
    token_hash: str
    survey_id: str
    survey_version: str
    language: str | None = None
    language_revision: int = 0
    language_source: str | None = None
    language_confirmed_at: str | None = None
    status: str = "active"
    current_index: int = 0
    question_revision: int = 0
    clarification_count: int = 0
    retries: int = 0
    partial: dict | None = None
    pending: dict | None = None
    reply: dict | None = None
    question_reply: dict | None = None
    answers: dict = field(default_factory=dict)
    prompts: dict = field(default_factory=dict)
    requests: dict = field(default_factory=dict)
    created_at: str = field(default_factory=_now)
    completed_at: str | None = None
    helper_accounts: dict = field(default_factory=dict)
    respondent: str | None = None


class MemoryStore:
    """shortcut: lost on restart, one process only; R5-04 swaps in Supabase.

    A replacement keeps the same three methods. `transaction` must be atomic:
    changes are visible only if the block and the write both succeed.
    """

    def __init__(self):
        self._sessions: dict[str, Session] = {}
        self._lock = threading.RLock()

    def create(self, session: Session):
        with self._lock:
            if len(self._sessions) >= MAX_SESSIONS:
                raise ApiError(429, "session_limit_reached")
            self._sessions[session.id] = session

    @contextmanager
    def transaction(self, session_id):
        with self._lock:
            if session_id not in self._sessions:
                raise ApiError(404, "session_not_found")
            draft = copy.deepcopy(self._sessions[session_id])
            yield draft
            self._sessions[session_id] = draft

    def page(self, offset, limit):
        with self._lock:
            return copy.deepcopy(list(self._sessions.values())[offset : offset + limit])


class Engine:
    def __init__(self, survey: Survey, store=None, inference=None, *, intake=None):
        self.survey = survey
        self.intake = intake
        self.store = store or MemoryStore()
        self.inference = inference  # R2 ProvisionalInferenceService or None.
        self._gpu = threading.Lock()  # One inference at a time; others get 429.

    # --- sessions and authorisation ---

    def create_session(self, survey_id, version=None):
        if survey_id != self.survey.id:
            raise ApiError(422, "unknown_survey")
        survey = self.intake if version == INTAKE_VERSION else self.survey
        if survey is None or (version is not None and survey.version != version):
            raise ApiError(422, "unknown_survey_version")
        token = secrets.token_urlsafe(32)
        session = Session(str(uuid.uuid4()), _hash(token), survey.id, survey.version)
        reply = None
        if version == INTAKE_VERSION:
            reply = self._set_reply(
                session,
                LANGUAGE_WELCOME,
                "en",
                "questionnaire",
                cache_key=f"{version}:welcome",
            )
        self.store.create(session)
        result = {"session_id": session.id, "session_token": token}
        if reply:
            result["reply"] = reply
        return result

    def authorize(self, session_id, token):
        try:
            with self.store.transaction(session_id) as s:
                if token and secrets.compare_digest(s.token_hash, _hash(token)):
                    return
        except ApiError as exc:
            if exc.status != 404:
                raise  # A storage outage must remain retryable.
        raise ApiError(401, "unauthorized")

    # --- R2 SessionLanguageStore port ---

    def get_language_state(self, session_id):
        with self.store.transaction(session_id) as s:
            return SessionLanguageState(
                s.id, s.language, s.language_revision, s.language_source
            )

    def compare_and_set_language(self, session_id, expected_revision, language, source):
        with self.store.transaction(session_id) as s:
            self._require_active(s)
            if s.language_revision != expected_revision:
                raise LanguageConflict("stale_language_revision")
            s.language, s.language_source = language, source
            s.language_revision += 1
            s.language_confirmed_at = _now()
            # Nothing rendered in the old language may be confirmed later.
            s.pending = s.partial = None
            s.prompts = {}
            if self._needs_respondent(s):
                self._set_reply(
                    s,
                    RESPONDENT_PROMPT[language],
                    language,
                    "questionnaire",
                    cache_key=f"{s.survey_version}:respondent",
                )
            else:
                self._ask(s)
            return SessionLanguageState(s.id, language, s.language_revision, source)

    # --- views ---

    def survey_for(self, s):
        if self.intake and s.survey_version == self.intake.version:
            return self.intake
        return self.survey

    def _needs_respondent(self, s):
        return s.survey_version == INTAKE_VERSION and s.respondent is None

    @staticmethod
    def _contributor(s):
        if s.respondent == "helper":
            return {"source": "patient", "entered_by": "helper", "relationship": None}
        return PATIENT_ENTRY

    def select_respondent(self, session_id, respondent, language_revision):
        with self.store.transaction(session_id) as s:
            self._require_active(s)
            if s.survey_version != INTAKE_VERSION or s.language is None:
                raise ApiError(409, "respondent_selection_unavailable")
            if s.language_revision != language_revision:
                raise ApiError(409, "stale_language_revision")
            if s.respondent is not None and s.respondent != respondent:
                raise ApiError(409, "respondent_already_selected")
            if s.respondent is None:
                s.respondent = respondent
                self._ask(s)

    def _question(self, s):
        return self.survey_for(s).questions[s.current_index]

    def _progress(self, s):
        return {"answered": s.current_index, "total": len(self.survey_for(s).questions)}

    def _set_reply(self, s, text, language, kind, *, cache_key=None):
        prompt_id = uuid.uuid4().hex
        s.prompts[prompt_id] = {"text": text, "language": language, "kind": kind}
        if kind == "questionnaire":
            s.prompts[prompt_id]["cache_key"] = (
                cache_key or f"{s.survey_version}:{self._question(s).id}"
            )
        s.reply = {
            "text": text,
            "language": language,
            "prompt_id": prompt_id,
            "audio_url": f"/api/voice/sessions/{s.id}/prompts/{prompt_id}/audio",
            "fallback_audio_url": None,  # R5-02/R2-06 reviewed clips do not exist yet.
        }
        return s.reply

    def _say(self, s, key):
        return self._set_reply(
            s, *self.survey.message(key, s.language or "en"), "clarification"
        )

    def _ask(self, s, *, acknowledged=False):
        q = self._question(s)
        s.question_revision += 1
        s.question_reply = self._set_reply(
            s, *self.survey.localized(q.text, s.language), "questionnaire"
        )
        if acknowledged:
            # Keep the displayed question and add a concise acknowledgement
            # to the audio after a confirmed save. Give that audio its own cache key.
            prompt = s.prompts[s.question_reply["prompt_id"]]
            prefix = SAVED_ACKNOWLEDGEMENT[prompt["language"]]
            prompt["text"] = f"{prefix} {prompt['text']}"
            prompt["cache_key"] += ":saved"

    def question_view(self, s):
        if s.status != "active" or s.language is None or self._needs_respondent(s):
            return None
        q = self._question(s)
        return {
            "id": q.id,
            "text": s.question_reply["text"],
            "type": q.type,
            "reply": s.question_reply,
            "revision": s.question_revision,
        }

    def view(self, session_id):
        with self.store.transaction(session_id) as s:
            return {
                "language": s.language,
                "language_revision": s.language_revision,
                "status": s.status,
                "question": self.question_view(s),
                "progress": self._progress(s),
                "reply": s.reply,
                "pending_answer": s.pending,
                "helper_accounts": s.helper_accounts,
                **(
                    {
                        "respondent": s.respondent,
                        "needs_respondent": bool(
                            s.status == "active"
                            and s.language
                            and self._needs_respondent(s)
                        ),
                    }
                    if s.survey_version == INTAKE_VERSION
                    else {}
                ),
            }

    def _response(self, s, status, *, next_question=None, answer_en=None, state=None):
        return {
            "status": status,
            "answer_en": answer_en,
            "answer_state": state,
            "next_question": next_question,
            "reply": s.reply,
            "progress": self._progress(s),
            "pending_answer": s.pending,
            "question_revision": s.question_revision,
        }

    # --- guards ---

    def _require_active(self, s):
        if s.status != "active":
            raise ApiError(409, f"session_{s.status}")

    def _require_question(self, s, question_id):
        self._require_active(s)
        if s.language is None:
            raise ApiError(409, "language_not_confirmed")
        if self._needs_respondent(s):
            raise ApiError(409, "respondent_not_selected")
        if self._question(s).id != question_id:
            raise ApiError(409, "stale_question")

    def _require_pending(self, s, pending_id, revision):
        self._require_active(s)
        self._require_active(s)
        p = s.pending
        if not p or p["id"] != pending_id or p["revision"] != revision:
            raise ApiError(409, "stale_answer_revision")

    def _replay(self, s, request_id, fingerprint):
        seen = s.requests.get(request_id)
        if seen is None:
            if len(s.requests) >= MAX_REQUESTS:
                raise ApiError(429, "session_request_limit")
            return None
        if seen[0] != fingerprint:
            raise ApiError(409, "request_id_reused")
        return seen[1]

    def _remember(self, s, request_id, fingerprint, response):
        s.requests[request_id] = (fingerprint, copy.deepcopy(response))
        return response

    # --- audio answers ---

    def submit_audio(
        self,
        session_id,
        question_id,
        request_id,
        audio_bytes,
        content_type,
        preprocessor,
        pending_id=None,
        revision=None,
        contributor=None,
    ):
        fingerprint = _hash(
            f"audio|{question_id}|{pending_id}|{revision}|"
            + hashlib.sha256(audio_bytes).hexdigest()
        )
        if contributor:
            fingerprint = _hash(
                f"{fingerprint}|{contributor['entered_by']}|"
                f"{contributor['relationship']}"
            )

        def check(s):
            self._require_question(s, question_id)
            if question_id == PAIN_ID:
                raise ApiError(422, "use_pain_form")
            if s.respondent and contributor and contributor != self._contributor(s):
                raise ApiError(409, "answer_contributor_changed")
            if s.pending or pending_id:
                self._require_pending(s, pending_id, revision)
            previous = s.partial or s.pending or {}
            if (
                contributor
                and previous
                and previous.get("contributor", PATIENT_ENTRY) != contributor
            ):
                raise ApiError(409, "answer_contributor_changed")

        started = time.perf_counter()
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            check(s)
            before = (s.language_revision, s.question_revision)
            language = SessionLanguageState(
                s.id, s.language, s.language_revision, s.language_source
            )
            context = self._question(s).context()
            spec = self._confirmation_spec(s)
        read_done = time.perf_counter()
        if self.inference is None:
            raise ApiError(503, "inference_unavailable")
        if not self._gpu.acquire(blocking=False):
            raise ApiError(429, "inference_busy")
        try:
            # Outside the store lock so a stop request is never blocked by a model.
            audio = preprocessor.normalize(audio_bytes, content_type)
            extra = {"confirmation": spec} if spec else {}
            result = self.inference.process(audio, language, context, **extra)
        finally:
            self._gpu.release()
        inference_done = time.perf_counter()
        try:
            with self.store.transaction(session_id) as s:
                if replay := self._replay(s, request_id, fingerprint):
                    return replay
                check(s)
                if (s.language_revision, s.question_revision) != before:
                    raise ApiError(409, "stale_question")
                previous = s.partial or s.pending or {}
                reporter = (
                    contributor or previous.get("contributor") or self._contributor(s)
                )
                response = self._apply_result(s, result)
                draft = (
                    s.pending
                    if response["status"] == "pending_confirmation"
                    else s.partial
                )
                if draft is not None:
                    draft["contributor"] = reporter
                return self._remember(s, request_id, fingerprint, response)
        finally:
            _log_answer_timing(
                started, read_done, inference_done, getattr(result, "latencies", {})
            )

    # --- typed answers ---

    def submit_text(
        self, session_id, question_id, question_revision, request_id, native_text
    ):
        """Input: answer typed in the session language | Action: translate and
        interpret it like a spoken answer | Output: public response (pending
        confirmation, clarification or retry). Nothing is saved until confirmed."""
        text = (native_text or "").strip()
        if not text:
            raise ApiError(422, "empty_answer")
        fingerprint = _hash(f"text|{question_id}|{question_revision}|{text}")

        def check(s):
            self._require_question(s, question_id)
            if question_id == PAIN_ID:
                raise ApiError(422, "use_pain_form")
            if s.pending or s.question_revision != question_revision:
                raise ApiError(409, "stale_question")

        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            check(s)
            language, context = s.language, self._question(s).context()
        if self.inference is None:
            raise ApiError(503, "inference_unavailable")
        if not self._gpu.acquire(blocking=False):
            raise ApiError(429, "inference_busy")
        english, interpretation, errors = None, None, ()
        try:
            # Outside the store lock, as for audio. A failed stage keeps the
            # typed text so the patient can still confirm or correct it.
            english = self.inference.translator.to_english(text, language).text
            interpretation = self.inference.qwen.interpret(english, context)
        except InferenceFailure as exc:
            errors = ({"code": exc.code},)
        finally:
            self._gpu.release()
        result = SimpleNamespace(
            native_transcript=text,
            english_translation=english,
            interpretation=interpretation,
            errors=errors,
        )
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            check(s)
            response = self._apply_result(s, result)
            return self._remember(s, request_id, fingerprint, response)

    def _apply_result(self, s, result):
        q = self._question(s)
        s.question_revision += 1
        if not (result.native_transcript or "").strip():
            s.retries += 1
            self._say(s, "retry")
            # Past the cap the client offers manual skip/unresolved controls.
            status = "retry" if s.retries <= MAX_RETRIES else "unresolved"
            return self._response(s, status)
        interpretation = result.interpretation
        if interpretation is None:
            # Keep the transcript so the patient can correct it by hand.
            fields, uncertainty = {}, None
            issues = [f"interpretation:{e['code']}" for e in result.errors]
        else:
            fields, uncertainty = interpretation.fields, interpretation.uncertainty
            issues = list(interpretation.issues)
        native, english = result.native_transcript, result.english_translation
        if s.partial:
            earlier_uncertainty = s.partial.get("uncertainty") or {}
            if earlier_uncertainty.get("explicit") and not (uncertainty or {}).get(
                "explicit"
            ):
                uncertainty = earlier_uncertainty
            fields, conflicts = merge_fields(s.partial["fields"], fields)
            issues = s.partial["issues"] + issues + conflicts
            native = f"{s.partial['native']}\n{native}"
            english = f"{s.partial['english']}\n{english or ''}"
        if interpretation and q.missing(fields) and s.clarification_count == 0:
            s.clarification_count = 1
            s.partial = {
                "fields": fields,
                "uncertainty": uncertainty,
                "issues": issues,
                "native": native,
                "english": english,
            }
            s.pending = None
            self._set_reply(
                s, *self.survey.localized(q.clarification, s.language), "clarification"
            )
            return self._response(s, "clarify")
        return self._present(
            s,
            native,
            english,
            fields,
            uncertainty,
            issues,
            prepared=getattr(result, "confirmation", None),
        )

    def _confirmation_spec(self, s):
        """Input: session | Action: describe R1's confirmation wording | Output:
        spec for the AI service to fill and back-translate in the answer call,
        or None when R1 will translate itself (English, or merged follow-up)."""
        if (
            not getattr(self.inference, "prepares_confirmation", False)
            or s.language in (None, "en")
            or s.partial  # A follow-up merges fields here, so wording would differ.
        ):
            return None
        q = self._question(s)
        return {
            "template": self.survey.message("confirm", "en")[0],
            "labels": [{"name": f.name, "label": f.label} for f in q.fields],
            # While a clarification is still possible, missing required fields
            # mean R1 asks one instead, so no confirmation is needed.
            "required": (
                [f.name for f in q.fields if f.required]
                if s.clarification_count == 0
                else []
            ),
        }

    def _present(
        self,
        s,
        native,
        english,
        fields,
        uncertainty,
        issues,
        prepared=None,
        *,
        direct_entry=None,
    ):
        """Input: interpretation (+ optional service back-translation) | Action:
        stage a pending answer and its confirmation | Output: public response."""
        q = self._question(s)
        issues = [i for i in dict.fromkeys(issues) if not i.endswith(":missing")]
        issues += [f"{name}:missing" for name in q.missing(fields)]
        answer_en = answer_summary(fields, [(f.name, f.label) for f in q.fields])
        # Fields are English. Translate the complete interpretation, rather than
        # inserting English values into a native template and labelling it native.
        text, language = self.survey.message("confirm", "en")
        text = fill(text, answer_en or english or native)
        translator = getattr(self.inference, "translator", None)
        if direct_entry is not None:
            text, language = self.survey.localized(PAIN_CHECK, s.language)
        elif (
            language != s.language
            and prepared
            and prepared.get("english") == text
            and prepared.get("language") == s.language
        ):
            # Same sentence, already back-translated inside the answer call.
            text, language = prepared["text"], s.language
        elif language != s.language and translator is not None:
            # Back-translation remains provisional and requires confirmation.
            try:
                text = translator.to_native(text, s.language).text
                language = s.language
            except InferenceFailure:
                pass  # Show English, labelled as English.
        previous = s.pending
        s.pending = {
            "id": previous["id"] if previous else uuid.uuid4().hex,
            "revision": previous["revision"] + 1 if previous else 1,
            "question_id": q.id,
            "contributor": (previous or {}).get("contributor") or self._contributor(s),
            "source_language": s.language,
            "native_transcript": native,
            "english_translation": english,
            "provisional_interpretation": {
                "fields": fields,
                "uncertainty": uncertainty,
                "answer_en": answer_en,
            },
            "confirmation_text": text,
            "confirmation_state": "pending",
            "validation_issues": issues,
        }
        if direct_entry is not None:
            s.pending["pain_entry"] = direct_entry
        self._set_reply(s, text, language, "confirmation")
        return self._response(s, "pending_confirmation", answer_en=answer_en)

    # --- patient decisions ---

    def submit_pain(self, session_id, question_revision, request_id, entry):
        try:
            fields = pain_fields(**entry)
        except ValueError as exc:
            raise ApiError(422, str(exc)) from exc
        fingerprint = _hash(
            f"pain|{question_revision}|{json.dumps(entry, sort_keys=True)}"
        )
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_question(s, PAIN_ID)
            if s.question_revision != question_revision or s.pending:
                raise ApiError(409, "stale_question")
            # Structured patient selections are already interpreted. They enter
            # the same revisioned confirmation transaction as voice drafts.
            response = self._present(
                s,
                "",
                "",
                fields,
                {"explicit": False, "evidence": ""},
                [],
                direct_entry=entry,
            )
            return self._remember(s, request_id, fingerprint, response)

    def decide(self, session_id, pending_id, revision, request_id, action):
        if action not in DECISIONS:
            raise ApiError(422, "unknown_action")
        fingerprint = _hash(f"decide|{pending_id}|{revision}|{action}")
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_pending(s, pending_id, revision)
            if action == "reject":
                s.pending = s.partial = None
                s.question_revision += 1
                self._say(s, "rejected")
                response = self._response(s, "rejected")
            else:
                response = self._save(s, action, request_id)
            return self._remember(s, request_id, fingerprint, response)

    def decide_question(
        self, session_id, question_id, question_revision, request_id, action
    ):
        if action not in QUESTION_DECISIONS:
            raise ApiError(422, "unknown_action")
        fingerprint = _hash(f"question|{question_id}|{question_revision}|{action}")
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_question(s, question_id)
            if s.question_revision != question_revision:
                raise ApiError(409, "stale_question")
            if action == "none":
                response = self._stage_none(s)
            else:
                response = self._save(s, action, request_id)
            return self._remember(s, request_id, fingerprint, response)

    def bedside(self, session_id, key):
        """Input: fixed question key | Action: translate it (and the answer
        buttons) into the patient's language and register it as a spoken prompt |
        Output: reply for playback, plus the translated answer labels."""
        if key not in BEDSIDE_QUESTIONS:
            raise ApiError(422, "unknown_bedside_question")
        translator = getattr(self.inference, "translator", None)
        with self.store.transaction(session_id) as s:
            language = s.language or "en"

            def say(text):
                if language == "en" or translator is None:
                    return text, "en"
                try:
                    return translator.to_native(text, language).text, language
                except InferenceFailure:
                    return text, "en"  # Show English, labelled as English.

            text, spoken = say(BEDSIDE_QUESTIONS[key])
            labels = {name: say(label)[0] for name, label in BEDSIDE_ANSWERS.items()}
            kept = s.reply  # Bedside questions must not replace the interview prompt.
            reply = self._set_reply(s, text, spoken, "bedside")
            s.reply = kept
            return {"reply": reply, "labels": labels, "machine_translated": spoken != "en"}

    def _stage_none(self, s):
        """Stage an explicit "none" as a pending answer: like a voice draft it is
        only saved after the patient confirms this exact revision."""
        q = self._question(s)
        if q.id not in NONE_QUESTIONS or s.pending:
            raise ApiError(422, "none_not_allowed")
        fields = {
            f.name: {"assertion": "absent", "value": None, "evidence": ""}
            for f in q.fields
            if f.required
        }
        return self._present(
            s, "", "", fields, {"explicit": False, "evidence": ""}, []
        )

    def _save(self, s, action, request_id):
        q = self._question(s)
        p = s.pending
        state = ANSWER_STATES[action]
        flagged = []
        if action == "confirm":
            if not p["provisional_interpretation"]["fields"]:
                raise ApiError(422, "nothing_to_confirm")
            flagged = [i for i in p["validation_issues"] if not i.endswith(":missing")]
            if flagged:  # A yes does not turn a flagged candidate into a fact.
                state = "unresolved"
        confirmed = state == "patient_confirmed"
        # Skip/decline keep no AI content at all.
        keep = p if p and action not in {"skip", "decline"} else None
        draft = keep["provisional_interpretation"] if keep else {}
        s.answers[q.id] = {
            "question_id": q.id,
            "contributor": (p or s.partial or {}).get("contributor")
            or self._contributor(s),
            "source_language": s.language,
            "language_revision": s.language_revision,
            "request_id": request_id,
            "status": state,
            "transcript": keep and keep["native_transcript"],
            "english_translation": keep and keep["english_translation"],
            "answer_en": draft.get("answer_en") if confirmed else None,
            "value": draft.get("fields") if confirmed else None,
            "unconfirmed_draft": None if confirmed else draft or None,
            "uncertainty": draft.get("uncertainty"),
            "validation_issues": keep["validation_issues"] if keep else [],
            "pending_id": p and p["id"],
            "revision": p and p["revision"],
            "decided_action": action,
            "decided_at": _now(),
            "needs_paramedic_verification": q.critical
            or not confirmed
            or bool(p["validation_issues"]),
            "paramedic_verification_status": "not_reviewed",
        }
        s.pending = s.partial = None
        s.clarification_count = s.retries = 0
        s.current_index += 1
        if s.current_index >= len(self.survey_for(s).questions):
            s.status, s.completed_at = "complete", _now()
            s.question_revision += 1
            self._say(s, "complete")
        else:
            self._ask(s, acknowledged=confirmed)
        return self._response(
            s,
            "unresolved" if state in {"unsure", "unresolved"} else "saved",
            next_question=self.question_view(s),
            answer_en=s.answers[q.id]["answer_en"],
            state=state,
        )

    # --- manual correction ---

    def correct(
        self,
        session_id,
        pending_id,
        revision,
        request_id,
        native_text=None,
        structured=None,
    ):
        if not (native_text or "").strip() and not structured:
            raise ApiError(422, "empty_correction")
        fingerprint = _hash(
            f"correct|{pending_id}|{revision}|{native_text}|{structured}"
        )
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_pending(s, pending_id, revision)
            p, q, language = copy.deepcopy(s.pending), self._question(s), s.language
            if p.get("pain_entry") is not None:
                raise ApiError(422, "use_pain_form")
        draft = p["provisional_interpretation"]
        native, english = p["native_transcript"], p["english_translation"]
        fields, uncertainty = draft["fields"], draft["uncertainty"]
        issues = p["validation_issues"]
        if (native_text or "").strip():
            if self.inference is None:
                raise ApiError(503, "inference_unavailable")
            if not self._gpu.acquire(blocking=False):
                raise ApiError(429, "inference_busy")
            try:
                native = native_text
                english = self.inference.translator.to_english(native, language).text
                result = self.inference.qwen.interpret(english, q.context())
            finally:
                self._gpu.release()
            fields, uncertainty = result.fields, result.uncertainty
            issues = list(result.issues)
        if structured:
            names = {f.name for f in q.fields}
            for name, item in structured.items():
                value, assertion = item.get("value"), item.get("assertion")
                if (
                    name not in names
                    or assertion not in ASSERTIONS
                    or (value is not None and not isinstance(value, str))
                    or len(value or "") > 1000
                    or (assertion == "present") != bool((value or "").strip())
                ):
                    raise ApiError(422, "invalid_correction")
                fields[name] = {
                    "value": value,
                    "evidence": "patient_correction",
                    "assertion": assertion,
                }
            dropped = set(structured) | {"interpretation", "uncertainty"}
            issues = [i for i in issues if i.split(":")[0] not in dropped]
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_pending(s, pending_id, revision)
            s.question_revision += 1
            response = self._present(s, native, english, fields, uncertainty, issues)
            return self._remember(s, request_id, fingerprint, response)

    def add_helper_account(
        self, session_id, question_id, request_id, account, translator=None
    ):
        """Attach a helper's own words independently of the patient's answer."""
        fingerprint = _hash(
            json.dumps(["helper", question_id, account], sort_keys=True)
        )
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_active(s)
            if question_id not in {q.id for q in self.survey_for(s).questions}:
                raise ApiError(422, "unknown_question")
        # Translate once on intake. A timeout leaves the original available,
        # and stopping the interview never waits for this provider call.
        english = None
        if translator is not None and account["source_language"] != "en":
            try:
                english = translator.to_english(
                    account["native_text"], account["source_language"]
                ).text
            except InferenceFailure:
                pass
        with self.store.transaction(session_id) as s:
            if replay := self._replay(s, request_id, fingerprint):
                return replay
            self._require_active(s)
            entry = {
                **account,
                "english_translation": english,
                "id": request_id,
                "question_id": question_id,
                "source": "helper",
                "entered_by": "helper",
                "recorded_at": _now(),
                "paramedic_verification_status": "not_reviewed",
            }
            s.helper_accounts.setdefault(question_id, []).append(entry)
            return self._remember(s, request_id, fingerprint, {"account": entry})

    # --- stop / handoff ---

    def stop(self, session_id):
        """Always allowed, idempotent. Drafts stay unconfirmed for the paramedic."""
        with self.store.transaction(session_id) as s:
            if s.status == "active":
                s.status, s.completed_at = "stopped", _now()
                self._say(s, "stopped")
            return {
                "status": s.status,
                "reply": s.reply,
                "progress": self._progress(s),
            }
