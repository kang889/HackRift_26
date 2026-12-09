# R2_INTEGRATION.md — Internal AI service integration reference

**Single integration reference for R1–R5.** Owner: R2. Version: internal API `v1`,
checkpoint R2-07, 8 December 2026. Every remaining R2 checkpoint must update this
file, the OpenAPI spec and the fixtures when an interface or behaviour changes.

| Artifact | Path |
| --- | --- |
| OpenAPI 3.1 spec (generated, contract-tested) | `backend/integration/r2/openapi.json` |
| Python client for R1 (stdlib only) | `backend/app/service/client.py` |
| Internal request/response fixtures | `backend/integration/r2/fixtures/internal/*.json` |
| Public-API mock fixtures (proposed R1 shapes) | `backend/integration/r2/fixtures/public_mock/*.json` |
| Service implementation | `backend/app/service/` (`api.py`, `schemas.py`, `backends.py`, `errors.py`) |
| Modal deployment | `backend/deploy/modal/ai_service.py` |
| Setup, evidence and results | `backend/deploy/modal/R2_07_SETUP.md`, `R2_07_EVIDENCE.json` |

## 1. Internal AI service vs public application API

There are **two different APIs**. Do not confuse them.

| | Internal AI service (this document) | Public application API (BUILD §7) |
| --- | --- | --- |
| Owner | R2 | R1 |
| Caller | **R1's backend only** (server-to-server) | Browser via R3's same-origin proxy |
| Paths | `/v1/health`, `/v1/ready`, `/v1/audio/...`, `/v1/transcribe`, `/v1/translate`, `/v1/interpret`, `/v1/answers/infer`, `/v1/tts` | `/sessions`, `/sessions/{id}/detect-language`, `/sessions/{id}/answers`, `/sessions/{id}/prompts/{prompt_id}/audio`, … |
| Auth | One server-side bearer token (`AI_SERVICE_TOKEN`) | Opaque per-session token (R1-05) |
| State | **Stateless.** No sessions, persistence, revisions, confirmation or progression | Sessions, pending revisions, confirmations, atomic saves |
| Status | `implemented and deployed` | `proposed`, pending R1-01 |

R3, R4 and R5 never call the internal service. They integrate with R1's public
API and, until it exists, with the mock fixtures in `fixtures/public_mock/`.
Never put the internal URL or token in browser code, the Next.js bundle, logs or
Git.

## 2. Architecture and responsibilities

```mermaid
flowchart LR
    B[Browser: R3 UI + R4 mascot] -->|public API, session token| R1[R1 FastAPI: sessions, revisions, confirmation, persistence]
    R1 -->|internal API, bearer token| G[R2 gateway, CPU: auth, bounds, audio, LID, Translator, TTS]
    G -->|Modal call, only for GPU capabilities| W[R2 GPU worker, L4: Whisper Large V3 FP16 + Qwen3-4B Q8]
    R1 --> DB[(R5 Supabase: drafts, confirmed answers, verification)]
    G -.-> AZ[Azure Translator and Speech]
```

| Component | Responsibility | Does NOT |
| --- | --- | --- |
| Gateway (CPU, 2 cores, 4 GiB) | Bearer auth before reading the body; 4.2 MB body bound; audio validation/normalization; SpeechBrain language suggestion; Azure translation; Azure TTS; readiness | Start the GPU for CPU capabilities; store anything |
| GPU worker (L4, 4 CPU, 16 GiB) | Whisper transcription with the confirmed language; Qwen provisional interpretation; combined pipeline. Models loaded once per container; restarts itself after a model timeout | Confirm, save, advance, generate questions or summaries |
| R1 | Session auth, current question and revisions, mapping internal results to public responses, clarification policy, confirmation transactions, persistence calls | — |

Both components scale to zero (min 0, max 1, scaledown 300 s). A CPU request
starts only the gateway; the first GPU request also starts the GPU worker.

## 3. Service URL and authentication

- **Base URL:** `https://kang889--voice-ai-service-ap.ap-south.modal.run` (Modal
  workspace `kang889`, environment `main`, app `voice-ai-service-ap`; gateway in
  `ap-southeast`, GPU in `ap`, routed via `ap-south`). Formerly
  `https://kang889--voice-ai-service.us-east.modal.run`.
- **Optional `confirmation`** on `POST /v1/answers/infer`: R1's English template,
  field labels and required names. The gateway fills the sentence and returns its
  provisional back-translation as `confirmation`, saving a separate translate call.
- **Header:** `Authorization: Bearer <AI_SERVICE_TOKEN>` on every endpoint except
  `GET /v1/health`.
- **Getting the token:** ask the R2 owner. It is stored in the Modal secret
  `voice-ai-service-auth` (key `AI_SERVICE_TOKEN`) and in the owner's gitignored
  `.cache/r2-07/ai-service.env`. Modal never displays secret values. Put it in R1's
  server-side environment (for example a Modal/Vercel/hosting secret) as
  `AI_SERVICE_TOKEN`, with `AI_SERVICE_URL` set to the base URL.
- Missing/wrong token → `401 unauthorized` with `WWW-Authenticate: Bearer`, checked
  **before** the request body is read. Unknown paths also return 401 without a token.
  If the service has no token configured it fails closed with `503
  service_auth_not_configured`.
- **Rotation:** `modal secret create voice-ai-service-auth --from-json <file> --force -e main`,
  then `modal deploy deploy/modal/ai_service.py -e main`, then update R1's secret.
- Optional `X-Request-ID` header (`^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`) is echoed
  in the response header and body; an invalid or missing value is replaced with a
  generated ID. Use R1's request ID so logs can be correlated without content.
- All responses carry `Cache-Control: no-store`.

## 4. Languages, audio and text formats

| Code | Language | Translator code | TTS voice (locale) |
| --- | --- | --- | --- |
| `en` | English | bypass | `en-SG-LunaNeural` (en-SG) |
| `zh` | Mandarin | `zh-Hans` | `zh-CN-XiaoxiaoNeural` (zh-CN) |
| `ms` | Malay | `ms` | `ms-MY-YasminNeural` (ms-MY) |
| `ta` | Tamil | `ta` | `ta-SG-VenbaNeural` (ta-SG) |
| `bn` | Bengali | `bn` | `bn-IN-TanishaaNeural` (bn-IN) |
| `tl` | Tagalog | `fil` | `fil-PH-BlessicaNeural` (fil-PH) |
| `id` | Indonesian | `id` | `id-ID-GadisNeural` (id-ID) |

API support is not reviewed conversational support. Disclose untested paths.

**Audio input** (JSON field `audio_base64` plus `content_type`):

- Containers/codecs: WebM/Opus, MP4/AAC, Ogg/Opus or Vorbis, PCM WAV. Magic bytes,
  actual codec and declared MIME must agree; omitted or
  `application/octet-stream` MIME uses detection.
- ≤ 3,000,000 decoded bytes (≈ 4,000,000 base64 characters); request body ≤ 4.2 MB.
- 0.25–20 s decoded duration; exactly one audio stream, no video. Language ID
  needs ≥ 1 s and uses the first 5 s. Silent/very quiet audio is rejected.
- Normalized internally to 16 kHz mono signed 16-bit PCM WAV. Recordings are not
  retained; temporary files are deleted on success and error.

**Audio output:** `POST /v1/tts` returns `audio/mpeg` (24 kHz, 48 kbit/s mono MP3)
with `X-TTS-Voice`, `X-TTS-Locale`, `X-TTS-Language`, `X-TTS-Kind`, `X-TTS-Cached`,
`X-TTS-Seconds` headers.

**Text bounds:** translation ≤ 4,000 characters; interpretation input ≤ 4,000; TTS
≤ 1,000; question text ≤ 1,000; 1–16 expected fields; descriptions ≤ 256.

## 5. Endpoint contracts

Full schemas: `backend/integration/r2/openapi.json`. Unknown request fields are
rejected (`422 invalid_request`). Validation errors list field **locations only**;
input values (possible patient text) are never echoed.

| Method and path | Purpose | Starts GPU | Success body |
| --- | --- | --- | --- |
| `GET /v1/health` | Liveness, **no auth** | No | `{status:"ok", service, api_version}` |
| `GET /v1/ready?gpu=&language_id=` | Component readiness; `gpu=true` starts/verifies the GPU worker; `language_id=true` preloads SpeechBrain | Only with `gpu=true` | `ReadinessResponse` |
| `POST /v1/audio/preprocess` | Validate and normalize audio | No | `{status:"ok", audio:{duration_seconds, rms_dbfs, sample_rate, channels, format}}` |
| `POST /v1/audio/detect-language` | Suggest language (CPU SpeechBrain) | No | `{status:"ok", audio, detection:{language, score, supported, needs_manual_selection, detected_label, needs_confirmation:true}, persisted:false}` |
| `POST /v1/transcribe` | Native Whisper transcript with the **confirmed** language | Yes | `{status:"ok"|"unresolved", session, native_transcript, seconds, metadata, errors}` |
| `POST /v1/translate` | `native→en` or `en→native` (English pivot only) | No | `{status:"ok", text, original_text, source_language, target_language, bypassed, seconds, provisional:true}` |
| `POST /v1/interpret` | Provisional structured interpretation of English text | Yes | `{status:"provisional"|"unresolved", question_id, question_revision, interpretation, errors, requires_confirmation:true, patient_confirmed:false, accepted_record:false}` |
| `POST /v1/answers/infer` | Audio → transcript → English → interpretation | Yes | `InferAnswerResponse` (below) |
| `POST /v1/tts` | Speak server-approved native text | No | `audio/mpeg` bytes |

**Shared inputs.**

```json
"session": {"session_id": "fictional-session-001", "language": "zh",
            "language_revision": 1, "language_source": "detected"}
```

`language_revision` must be ≥ 1 (a confirmed language). Detection alone is not
confirmation. The service does not look anything up; it echoes `session_id`,
`language`, `language_revision`, `question_id` and `question_revision` so R1 can
reject a result that no longer matches its current state.

```json
"question": {
  "question_id": "allergies", "question_revision": 1,
  "questionnaire_version": "demo-0.1-unreviewed",
  "text": "What medicine are you allergic to and what reaction occurs?",
  "fields": [
    {"name": "allergen", "description": "Reported drug allergen", "role": "allergen"},
    {"name": "reaction", "description": "Reported reaction", "role": "reaction"}
  ]
}
```

Field `name`: `^[a-z][a-z0-9_]{0,63}$`, unique. `role` is one of `text`,
`medication_class`, `medication_name`, `dose`, `frequency`, `boolean`, `allergen`,
`reaction`.

**Interpretation** (inside interpret/infer responses):

```json
"interpretation": {
  "fields": {
    "allergen": {"value": "penicillin", "evidence": "I'm allergic to penicillin", "assertion": "present"},
    "reaction": {"value": "a rash", "evidence": "so I get a rash", "assertion": "present"}
  },
  "uncertainty": {"explicit": false, "evidence": ""},
  "issues": [],
  "seconds": 1.654,
  "metadata": {"model": "qwen3-4b-instruct-2507-q8_0", "finish_reason": "stop"},
  "provisional": true
}
```

`assertion`: `present` (value set), `absent` (explicit negative, value null),
`unknown` (patient does not know), `declined` (refused), `insufficient_detail`
(not provided; value null, evidence empty). `issues` lists conservative
source-check flags (for example `medication_name:specific_name_not_provided`);
these need review, not silent repair.

**InferAnswerResponse** keys: `status`, `request_id`, `session_id`, `language`,
`language_revision`, `question_id`, `question_revision`, `native_transcript`,
`english_translation`, `interpretation`, `latencies` (`whisper`, `translator`,
`qwen`, `total` seconds), `metadata`, `errors`, `requires_confirmation:true`,
`patient_confirmed:false`, `accepted_record:false`.

**Error envelope** (all non-2xx except combined-inference stage errors):

```json
{"status": "error", "request_id": "…",
 "error": {"component": "audio", "code": "audio_too_large", "retryable": false, "fields": []},
 "fallback": null}
```

`fallback` is `"display_text"` for TTS failures.

## 6. Processing states

| Internal `status` | Meaning | Typical R1 public mapping |
| --- | --- | --- |
| `ok` | Capability succeeded (preprocess, detect, transcribe, translate) | Continue the flow |
| `provisional` | A shaped candidate without flagged issues. **Not confirmed, not verified** | Create pending revision → `pending_confirmation` |
| `unresolved` | Empty transcript, missing details, malformed/truncated model output or flagged evidence. Any shaped candidate is kept for review | R1's completeness rules: one reviewed clarification (`clarify`), manual correction, or patient-chosen `unresolved` |
| `error` | Model/provider/timeout failure. Earlier successful stages are preserved | `retry`; never advance |

Combined inference returns `status:"error"` in the **same InferAnswerResponse
shape** with a non-2xx HTTP status (for example 504 for `translator_timeout`) so
R1 can still use a preserved `native_transcript` for manual correction.

## 7. Errors, timeouts and retries

| HTTP | Typical codes | Retry? |
| --- | --- | --- |
| 401 | `unauthorized` | No; fix configuration |
| 413 | `request_too_large`, `audio_too_large` | No |
| 415 | `unsupported_audio_container`, `unsupported_or_mismatched_audio_mime`, `unsupported_audio_codec`, `audio_only_single_stream_required` | No |
| 422 | `invalid_request`, `invalid_audio_base64`, `audio_too_short`, `audio_too_long`, `silent_or_too_quiet_audio`, `invalid_or_corrupt_audio`, `language_sample_too_short`, `english_pivot_required` | No; ask the patient to re-record or fix input |
| 429 | `gpu_busy`, `cpu_busy`, `network_busy` | Yes, with backoff |
| 502 | `translator_http_failure`, `tts_synthesis_failed`, `qwen_http_failure`, … | Yes once, except `tts_authentication_failed` |
| 503 | `verified_language_model_cache_required`, `whisper_worker_unavailable`, `gpu_runtime_startup_failed`, `translator_configuration_error`, `service_auth_not_configured` | Yes once, except configuration codes |
| 504 | `*_timeout`, `*_deadline_exceeded` | Caller's choice; not retried by the client by default |
| 500 | `internal_error` (opaque) | Once at most |

The `retryable` flag in every error is authoritative. Unresolved outcomes are
never transport-retryable: the patient re-records or corrects.

| Bound | Value |
| --- | --- |
| Gateway deadline: preprocess / detect-language | 20 s / 45 s (includes first SpeechBrain load) |
| Gateway deadline: translate / TTS | 30 s / 30 s |
| Gateway deadline: transcribe / interpret / infer / `ready?gpu=true` | 140 s (includes a GPU cold start; below Modal's 150 s web limit) |
| Worker: Whisper / Qwen inference | 30 s each; the timed-out process is killed and the runtime restarts on the next request |
| Azure Translator / Speech socket | 12 s |
| FFmpeg probe / decode | 5 s / 10 s |
| GPU container startup | ≤ 300 s (Modal `startup_timeout`); models measured 12.3 s |
| Concurrency | GPU 1 request at a time (second → 429, not queued); CPU 2; network 8 |
| Client default | 150 s timeout; 1 retry for 429/502/503 and transport errors, 1 s backoff, same request ID |

All internal endpoints are side-effect free, so retries cannot duplicate data. A
retried TTS call costs another synthesis unless cached.

## 8. Patient confirmation requirements (all roles)

- Every interpretation is **provisional**. `requires_confirmation` is always true;
  `patient_confirmed` and `accepted_record` are always false. Never map an internal
  result directly to a saved or confirmed answer.
- Only R1, after an explicit patient decision bound to the exact pending answer ID
  and revision, may save a patient-confirmed answer. Patient confirmation is not
  paramedic verification; critical medication/dose/allergy facts still need it.
- Back-translation (`/v1/translate` en→native) is a proposed wording for the patient
  to judge, not proof of correctness.
- Never confirm based on TTS playback completion. Touch controls stay available.
- `unknown`, `absent`, `declined` and `insufficient_detail` are distinct. Do not
  convert one into another or into a negative answer.

## 9. Copy-paste examples

**Python (R1 backend).** Synchronous; call it from a threadpool, not FastAPI's
event loop.

```python
from starlette.concurrency import run_in_threadpool
from app.service.client import AiServiceClient, AiServiceError

ai = AiServiceClient()  # reads AI_SERVICE_URL and AI_SERVICE_TOKEN (server-side)

session = {"session_id": sid, "language": state.language,
           "language_revision": state.revision, "language_source": state.source}
question = {"question_id": q.id, "question_revision": q.revision,
            "questionnaire_version": survey_version,
            "text": q.text_en, "fields": q.expected_fields}
try:
    result = await run_in_threadpool(
        ai.infer_answer, upload_bytes, upload_mime, session, question,
        request_id=request_id)
except AiServiceError as exc:
    partial = (exc.body or {}).get("native_transcript")  # may be preserved
    # map exc.status / exc.retryable to public "retry"; never advance
```

```python
# Speak a reviewed question (cacheable) or a confirmation (never cached).
mp3, meta = ai.synthesize("您今天主要有什么不舒服？", "zh", "questionnaire",
                          prompt_id="chief_complaint.v1")
mp3, meta = ai.synthesize(confirmation_text, "zh", "confirmation")
# On AiServiceError with exc.fallback == "display_text": keep showing the text.
```

**curl (bash).**

```bash
export AI_SERVICE_URL=https://kang889--voice-ai-service-ap.ap-south.modal.run
export AI_SERVICE_TOKEN=...   # from the R2 owner; never commit
curl -s "$AI_SERVICE_URL/v1/health"
curl -s -H "Authorization: Bearer $AI_SERVICE_TOKEN" "$AI_SERVICE_URL/v1/ready?gpu=true"
curl -s -H "Authorization: Bearer $AI_SERVICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"我对青霉素过敏","source_language":"zh","target_language":"en"}' \
  "$AI_SERVICE_URL/v1/translate"
curl -s -H "Authorization: Bearer $AI_SERVICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"您今天主要有什么不舒服？","language":"zh","prompt_id":"chief_complaint.v1"}' \
  -o prompt.mp3 "$AI_SERVICE_URL/v1/tts"
```

**PowerShell.**

```powershell
$h = @{ Authorization = "Bearer $env:AI_SERVICE_TOKEN" }
$audio = [Convert]::ToBase64String([IO.File]::ReadAllBytes("answer.webm"))
$body = @{ audio_base64 = $audio; content_type = "audio/webm;codecs=opus" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Headers $h -ContentType "application/json" `
  -Body $body "$env:AI_SERVICE_URL/v1/audio/detect-language"
```

**Mocking (no network, no token).** Every fixture is
`{fictional, endpoint, http_status, request, response}`:

```python
import json, pathlib
from unittest.mock import Mock
fx = pathlib.Path("backend/integration/r2/fixtures/internal")
ai = Mock()
ai.infer_answer.return_value = json.loads(
    (fx / "infer_answer_zh_allergy.json").read_text("utf-8"))["response"]
```

To exercise the real request validation locally with fake models, build the app
with injected backends: `create_app(fake_backends, ServiceSettings(auth_token="test"))`
(see `tests/test_ai_service.py`, `Harness`).

## 10. Role-specific handover

### R1 — Backend

1. **Language detection.** Call `/v1/audio/detect-language`. Return the public
   detection response, adding `language_revision` from your session store.
   `needs_confirmation` is always true; `needs_manual_selection` true → offer manual
   selection. Persist only an explicit patient choice through your compare-and-set
   port (`SessionLanguageStore` in `backend/app/language_id.py` documents the
   contract). Do not rerun detection for every answer.
2. **Warm-up.** After language confirmation, fire `GET /v1/ready?gpu=true` in the
   background so the GPU cold start (about 24 s measured) overlaps the first
   spoken question. Preload LID with `language_id=true` at session creation if
   detection latency matters.
3. **Answers.** Authorize the session, load the confirmed language state and the
   current question/revision, then call `/v1/answers/infer` with `session` and
   `question`. Before using the result, check that the echoed `session_id`,
   `language_revision`, `question_id` and `question_revision` still match your
   current state; if not, discard it (public 409 stale).
4. **Mapping.** `provisional` → create a new pending answer revision (draft, via
   R5's repository), build confirmation text (R5's reviewed template for structured
   values, or `/v1/translate` en→native for free text), speak it with
   `/v1/tts` `kind:"confirmation"`, and return public `pending_confirmation` with
   `next_question:null` and unchanged progress. `unresolved` → apply R5's
   completeness rules: at most one reviewed clarification, then manual correction or
   patient-chosen unresolved. `error`/429/5xx → public `retry`, no advance; offer
   manual correction using a preserved `native_transcript`.
5. **Confirmation transactions, revisions, idempotency, persistence and
   progression are R1's**; the internal service holds no state to compare against.
6. **Concurrency.** The GPU handles one request at a time. Serialize GPU calls or
   treat `429 gpu_busy` as retryable with backoff; do not hold the patient's UI
   in silence: return public `retry`/`processing` states.
7. **Timeouts.** Set your outbound timeout ≥ 150 s for GPU calls, or warm first.
   Never run the synchronous client on the async event loop.

### R3 — Frontend

- Record with `MediaRecorder` using a negotiated MIME (`audio/webm;codecs=opus`,
  `audio/mp4`, `audio/ogg;codecs=opus`). Stop at ≤ 20 s and ≤ 3,000,000 bytes;
  reject < 0.25 s locally. Language detection needs ≥ 1 s of speech.
- Upload only to R1's public endpoints through the same-origin proxy (multipart per
  BUILD §7). Never call the internal service or hold its token.
- Play prompts from R1's prompt-audio route as `audio/mpeg` Blob URLs. Disable
  recording during playback so the bot's audio is never recorded; offer replay.
- **Text fallback:** if prompt audio fails (`fallback: "display_text"` or a playback
  error), keep the text visible, show replay disabled or a reviewed fallback clip if
  provided, and keep touch controls usable. Never block the interview on audio.
- **Confirmation states:** `pending_confirmation` shows the native transcript, the
  proposed interpretation (clearly labelled “proposed”), and Confirm / Reject /
  Correct / Unsure / Skip / Decline / Unresolved controls bound to
  `pending_answer.id` and `revision`. Never treat a pending answer as saved; only
  `saved` advances. 409 stale → reload session state.
- Use `fixtures/public_mock/*.json` (each has `suggested_ui_state`) until R1's
  routes exist. Those shapes are **proposed** and may change in R1-01.

### R4 — Mascot and design

Proposed mapping from the shared UI states (TEAM_PLAN G0) to mascot behaviour.
The mascot reflects R3's state only; it never owns recording, API calls or medical
decisions.

| UI state | Trigger (R3/R1 event) | Proposed mascot behaviour | Must not imply |
| --- | --- | --- | --- |
| `idle` | Before consent / between turns | Calm resting loop | — |
| `detecting` | Language sample uploaded (R1 → detect-language) | Attentive "thinking" | That the language is decided |
| `confirming` | Detection returned (always needs confirmation) | Inviting gesture toward language choices | Automatic selection |
| `speaking` | Prompt audio actually playing (playback events, not request start) | Mouth/gesture loop; optional amplitude-driven | — |
| `listening` | Microphone recording active (never during playback) | Ear/lean-in animation | — |
| `processing` | Answer uploaded, awaiting R1 | Thinking loop | Progress or success |
| `warming` (substate) | Processing > ~5 s or R1 reports warm-up | Patient "getting ready" loop and text "Preparing…" | An error |
| `clarifying` | Public `clarify` (one reviewed follow-up) | Curious, gentle tilt | That the first answer was wrong |
| `awaiting_answer_confirmation` | Public `pending_confirmation` | Neutral, attentive; label "Proposed — please check" | Saved, confirmed or medically verified |
| `correcting` / `manual_input` | Patient rejected or is editing | Supportive, waiting | Fault on the patient |
| `retry` | Public `retry` (internal 429/5xx/504 or unusable audio) | Gentle "let's try again" | Alarm |
| `error` | Unrecoverable failure; show stop/handoff | Apologetic, still; prominent human-help path | Emergency status |
| `complete` | Interview finished | Warm closing | Clinical verification |

A "saved" acknowledgement may appear only on public status `saved` after an
explicit patient decision. Provide reduced-motion fallbacks and status text, not
colour alone.

### R5 — Questionnaire, data and dashboard

- **Question definitions** are supplied by R1 per request as `QuestionDefinition`
  (section 5) from R5's versioned `survey.json`: canonical `question_id`,
  `question_revision`, `questionnaire_version`, English `text` (interpretation
  context) and `fields[]` with `name`, reviewed `description` and `role`. Nothing
  questionnaire-specific is hardcoded in R2. Keep medication class/form, specific
  name, dose (amount + unit) and frequency as separate fields with the matching roles.
- **Reviewed multilingual prompts** are R5's. R1 sends the reviewed native text to
  `/v1/tts` with `kind:"questionnaire"` and a stable `prompt_id`. Recommended form:
  `<question_id>.<template_version>` (for example `chief_complaint.v1`,
  `medicines.clarify_name.v1`). The cache key also includes a hash of the text, so
  revised wording is resynthesized automatically. Confirmation and clarification
  text personalised to a patient uses `kind:"confirmation"`/`"clarification"` and is
  never cached.
- **Validation rules.** The service returns per-field `assertion`, `evidence`,
  `issues` and `uncertainty`. Completeness rules (which fields are required, when a
  short answer is sufficient, which single clarification to ask) are R5-defined and
  R1-implemented; R2-09 may later provide reusable, injectable validation helpers.
- **Storage.** Persist native transcript, English translation, provisional
  interpretation, patient-confirmed answer and paramedic verification as separate
  records. Internal results are drafts until R1 records an explicit decision.
- **Fallback assets.** Reviewed pre-recorded fallback clips (if any) are R5/R3's;
  the internal service guarantees the display-text fallback only.

## 11. Dependency and ownership matrix

| Concern | R1 Backend | R2 AI/cloud | R3 Frontend | R4 Design | R5 Medical/data |
| --- | --- | --- | --- | --- | --- |
| Internal AI service, models, Modal | Consumer | **Owner** | — | — | — |
| Public API routes, session auth | **Owner** | Contract input | Consumer | — | Consumer |
| Language confirmation persistence (CAS) | **Owner** | Port definition | UI | Visuals | Storage |
| Pending revisions, confirmation transactions | **Owner** | Never | UI controls | Visuals | Storage/provenance |
| Persistence, migrations, summary, dashboard | Calls | Never | — | Dashboard UX support | **Owner** |
| Questionnaire definitions, reviewed wording, prompt IDs | Passes to R2 | Consumes as input | Displays | — | **Owner** |
| Completeness rules and clarification selection | **Implements** | R2-09 helpers (future) | Displays | Visuals | **Defines** |
| Recording, playback, proxy | Server side | Format limits | **Owner** | Visuals | — |
| Mascot states | Supplies status | State semantics | Drives props | **Owner** | — |
| TTS audio and fallback assets | Serves | Synthesis | Plays | — | Reviewed fallback clips |
| Secrets | Holds `AI_SERVICE_TOKEN` server-side | Issues/rotates | Never holds | — | Supabase keys |

Current dependency status: R2 internal service **available**; R1 public API,
R5 reviewed definitions and R3 integration **pending**. Use mocks until then.

## 12. Known limitations

- **No medical validation.** R2-03's autonomous quality gate failed (translation
  32/49, validated pipeline 13/49). Patient confirmation mitigates risk; it does not
  make outputs accurate. R2-07 verification used two existing fictional clips only.
- **Cold starts.** Measured: gateway about 6 s, first language detection about 10 s
  (SpeechBrain loads lazily), first GPU answer about 24 s (models 12.3 s). Warm
  combined inference: 2.9–3.3 s on the server, 5.5–6.0 s from a Singapore client.
- **Region and network overhead.** The endpoint is `us-east`; each request from
  Singapore added about 1.3–2.7 s (new TLS connection, base64 upload). R2-08 scope.
- **Single GPU slot, single container.** Concurrent patients receive `429 gpu_busy`.
- **Language ID** scores are uncalibrated; the English medication clip scored 0.66
  and correctly triggered manual selection. Earlier C results include an
  Indonesian→Javanese error.
- **Translation** is English-pivot only. Back-translation is unreviewed.
- **TTS** verified live for all seven voices in R2-06; R2-07 re-checked Mandarin
  only. No fluent-speaker listening review. The prompt cache is per-container memory
  and empties after scale-down.
- **Auth** is one shared bearer token for R1's backend, without per-caller identity.
  `GET /v1/health` is public and reveals no configuration.
- A gateway deadline cancels an in-flight GPU call; Modal may then recycle the GPU
  container (next call cold). This path is not exercised live.
- Modal's synchronous web requests are limited to 150 s; deadlines stay below it.
- Public-mock fixtures are proposed shapes pending R1-01, not an implemented API.

## 13. Change control

- `v1` paths, schemas, status values, error codes, HTTP mapping and authentication
  are the stable contract. **R2-08** may only make additive, backward-compatible
  changes; a break requires `/v2` alongside `/v1` and teammate agreement.
- **R2-09** validation/clarification logic must be injectable and independently
  testable with injected questionnaire definitions and mocked session context; R1
  keeps progression, confirmation transactions and persistence.
- Any interface change updates this file, regenerates the spec
  (`uv run python -m app.service.export_openapi`), regenerates fixtures
  (`uv run python integration/r2/build_fixtures.py`) and keeps
  `tests/test_ai_service.py` passing (it fails if the committed spec or fixtures
  drift from the implementation).
