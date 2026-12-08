# BUILD.md — Patient-Confirmed Multilingual Voice Interviewer

**Final hackathon architecture, 8 December 2026.** Patient confirmation is mandatory before an interpreted answer is saved as patient-confirmed. This is information collection, not autonomous clinical assessment. Production deployment is not authorised by this revision.

**Checkpoint status:** R2-03 (including B/C) is closed as **experiment completed, autonomous quality gate failed**. R2-01/R2-02 infrastructure is reused. R2-04 remains ready for review; R2-05 adapters are implemented and ready for review (two-clip integration smoke passed). R2-06 Azure TTS adapter is ready for review (seven-language CPU smoke passed). **R2-07 standalone internal AI service is deployed and ready for review** (see below). R2-08 and R2-09 remain future work. Model selection is finished. No further model downloads or large comparative benchmarks.

**R2-07 internal AI service:** an authenticated, server-to-server Modal service (`voice-ai-service`, workspace kang889, environment `main`) exposes audio preprocessing/language detection, transcription, translation, provisional interpretation, combined answer inference, TTS and health/readiness. It is **not** R1's public application API and has no persistence, sessions, confirmation transactions or progression. Every teammate integration starts from [R2_INTEGRATION.md](R2_INTEGRATION.md); setup and actual evidence are in [R2-07 setup](backend/deploy/modal/R2_07_SETUP.md). R1 calls it only from the backend; browsers never receive its URL or token.

Historical results remain unchanged: [R2-03](backend/deploy/modal/R2_03_BENCHMARK.md), [R2-03B](backend/deploy/modal/R2_03B_BENCHMARK.md), [R2-03C](backend/deploy/modal/R2_03C_BENCHMARK.md), [C failures](backend/deploy/modal/R2_03C_FAILURES.md), [C setup](backend/deploy/modal/R2_03C_SETUP.md). C's fresh synthetic set achieved 32/49 meaning-preserving translated answers, 13/49 correct validated candidates and 4.28/6.67 s processing median/P95. These results do not establish medical validity. Patient confirmation mitigates risk; it does not make the models accurate or clinically verified.

**R2-05 implementation:** `backend/app/inference/` exposes normalized-audio native ASR, bidirectional translation, role-aware provisional extraction and a combined service. It never confirms/saves/advances; R1/R5 still own authorized sessions, pending revisions, explicit patient decisions and persistence. See [R2-05 interfaces, results and handoff](backend/deploy/modal/R2_05_SETUP.md). Shared frontend API contracts remain unchanged. Both model processes and the temporary integration app are stopped.

## 1. Objective and scope

A consenting patient speaks with a mascot, sees and hears questions and interpreted answers in their confirmed language, and confirms or corrects each interpretation. Python controls the questionnaire; a paramedic reviews the resulting English history. Participation must never delay urgent care. Use fictional patient records throughout hackathon development.

Seven-language target: English `en`, Mandarin `zh`, Malay `ms`, Tamil `ta`, Bengali `bn`, Tagalog `tl`, Indonesian `id`. Model/API acceptance is not reliable-language certification. Reviewed questions, confirmation labels, clarification templates and manual-input fallbacks are required for each advertised language. Record actual conversational results during integration; disclose unreviewed or untested language paths.

Voice is the normal input, with clearly labelled touch controls and manual correction as reliable alternatives. Push-to-talk remains the MVP default. Do not record TTS playback. No training, autonomous diagnosis, triage, treatment recommendations, unrestricted LLM question generation or LLM summaries.

## 2. Final architecture and responsibilities

```mermaid
flowchart TD
    P[Patient: voice, text and touch] <--> W[Next.js and mascot]
    W <-->|Authenticated same-origin proxy| F[FastAPI: deterministic orchestration]
    F --> L[SpeechBrain CPU: suggest language]
    L --> LC[Patient confirms or manually selects language]
    F --> A[Whisper Large V3 FP16: native transcript]
    A --> T[Azure Translator v3: native to English]
    T --> Q[Qwen3-4B-Instruct-2507 Q8: provisional structured interpretation]
    Q --> V[Python: validation and completeness]
    V --> C[Reviewed confirmation template or translated free text]
    C --> S[Azure TTS and displayed native text]
    S --> P
    P --> D[Confirm exact revision / reject / correct / unsure / skip / decline]
    D --> H[Python: patient-confirmed record or explicit unresolved state]
    H --> DB[(Supabase: separate drafts, confirmed answers and verification)]
    DB --> R[Python summary and paramedic review]
```

| Component | Responsibility |
| --- | --- |
| SpeechBrain VoxLingua107 | CPU language suggestion and uncalibrated confidence; never silently confirm |
| Whisper Large V3 FP16 / faster-whisper | Native-language transcript using confirmed language; not Turbo |
| Azure Translator Text REST v3.0 | Native → English and English → native free-text confirmation; English bypass; back-translation is not verification |
| Qwen3-4B-Instruct-2507 Q8 | Interpret the current question and English answer; one provisional schema-constrained extraction; no persistence, progression, summaries or generated questions |
| Deterministic Python / FastAPI | Validate types/evidence/numbers/units/polarity; completeness, bounded clarification, confirmation state, atomic save/progression and template summaries |
| Azure Speech | TTS for server-approved localized questions, clarification and confirmations; reviewed static fallback |
| Next.js / mascot | Capture/playback, visible transcript/interpretation, accessible confirmation/correction controls; mascot only reflects UI state |
| Supabase / dashboard | Durable session and revision state, drafts separate from confirmed answers, paramedic verification and audit trail |
| Modal L4 | Whisper and Qwen resident simultaneously; SpeechBrain on CPU; scale to zero |

Qwen3-8B and MERaLiON are excluded from the **planned active runtime**. Preserve their cached weights, benchmark results and experimental implementations. Existing `modal_app.py` and benchmark entrypoints are historical smoke infrastructure, not the final production entrypoint. R2-07's `backend/deploy/modal/ai_service.py` is the standalone internal AI service; it reuses `modal_app.runtime_image`, the existing locks and the `/models` Volume without changing them.

## 3. Conversation and confirmation state

```text
CONSENT → DETECT_LANGUAGE → CONFIRM_LANGUAGE or MANUAL_LANGUAGE_SELECTION
→ ASK_QUESTION → LISTEN → NATIVE_TRANSCRIPT → ENGLISH_TRANSLATION
→ PROVISIONAL_INTERPRETATION → VALIDATE
→ [missing answer detail: ONE_REVIEWED_CLARIFICATION → LISTEN → VALIDATE]
→ PRESENT_NATIVE_INTERPRETATION → AWAITING_ANSWER_CONFIRMATION
→ [reject/correct: NEW_PENDING_REVISION → PRESENT_NATIVE_INTERPRETATION]
→ [confirm: ATOMIC_SAVE_PATIENT_CONFIRMED_ANSWER_AND_PROGRESS]
→ NEXT_QUESTION → COMPLETE → DETERMINISTIC_ENGLISH_SUMMARY → PARAMEDIC_REVIEW
```

No interpreted answer is automatically accepted, even if all validation checks pass. Before confirmation, display the original native transcript and interpreted answer where useful; speak the proposed meaning using reviewed labels/templates for structured medical values. Free-text confirmation may use Azure back-translation. Do not silently fix drug names/doses or treat repeated translations as proof.

Required paths: **Confirm**, **Reject / speak again**, **Correct manually**, **Unsure**, **Skip**, **Decline**, and **Unresolved / paramedic review**. Explicit uncertainty must survive confirmation. Skip means skipped/not-asked, not a negative answer; decline is a refusal, not unknown. Touch controls remain available when spoken confirmation is unreliable. R1 must define deterministic spoken-command matching; ambiguous speech cannot imply consent.

Bind every decision to session, question ID, pending answer ID, exact revision and request ID. A correction creates a new revision and clears previous confirmation. An old confirmation returns 409, never confirms a newer candidate. Reject does not save the rejected interpretation or advance. A patient's explicit skip/decline/unresolved choice may save that state under questionnaire policy, without saving unconfirmed AI facts. Save and progress update are atomic and idempotent. Failed persistence never shows success. Reconnect restores the exact pending revision and reply.

Preserve current UI states; add `awaiting_answer_confirmation`, `correcting` and `manual_input`. Existing `confirming` continues to mean language confirmation. R3 owns the UI flow, R4 its presentation, R1 state transitions. No full interview implementation is part of R2-04.

## 4. Repository and ownership

Keep the established Next.js App Router / TypeScript frontend, minimal FastAPI backend, uv dependency management and Supabase migrations layout. Actual BUILD filename in this checkout is `BUILD (5).md`; The updated TEAM_PLAN.md is included in the repository; the supplied Downloads copy is kept in sync.

R2 owns `backend/app/audio.py`, `language_id.py`, future Whisper/Translator/Qwen/TTS adapters and Modal lifecycle. R1 owns routes, authentication, session state and questionnaire progression. R5 owns questionnaire data, persistence/migrations, deterministic summary and dashboard. R3 owns recording, API client/proxy and patient flow; R4 owns mascot and design. Do not modify teammates' implementation files to simulate completed integration. Use explicit ports and mocks until their dependencies exist.

R2-04 integration notes and standalone evidence: `backend/deploy/modal/R2_04_SETUP.md`. No local heavy model libraries are required for its mocked unit tests. Existing pinned Python 3.11 inference image supplies CPU Torch, SpeechBrain and FFmpeg; local FastAPI development retains its existing Python environment.

## 5. Models and audio setup

Reuse `voice-survey-models` mounted at `/models`, its verified manifests and all cached weights. Final active pins: VoxLingua107 `0253049ae131d6a4be1c4f0d8b0ff483a0f8c8e9`, Whisper `edaa852ec7e145841d8ffdb056a99866b5f0a478`, Qwen 4B Q8 `e6f794d44f9395d0184a966c27b5ae99ea356fcb`; existing CUDA llama.cpp b8762 `073bb2c20b5b2c919469653214aaa1a9895816a2`. File hashes/licences and runtime dependency locks are preserved in the R2-02/B setup and pin files. No new downloads. No models are medically validated.

Initialize SpeechBrain once per worker on CPU from verified local files, and Whisper/Qwen once per eventual GPU container. Qwen uses the correct chat template, thinking disabled, low/deterministic decoding and constrained JSON. R2-05 provides these reusable provisional adapters in `backend/app/inference/`; C's failed 8B schema/validator is experimental evidence, not a production validator.

R2-04 audio contract: max 3,000,000 input bytes, 0.25–20 seconds decoded audio; LID requires at least 1 second and uses up to the first 5 seconds. Accept browser WebM/Opus, MP4/AAC, Ogg/Opus or Vorbis, and PCM WAV when magic, actual codec/container and declared MIME agree. Normalize to 16,000 Hz, mono, signed 16-bit little-endian PCM WAV. Bound probe/decode time and decoded output; reject empty, malformed, corrupt, overlong, oversized, video-containing and silent/very quiet inputs. RMS/active-frame thresholds are configurable heuristics, not a speech/medical classifier. FFmpeg must be installed by the runtime; no automatic binary download.

Return a language suggestion and score, **always requiring patient confirmation**. Only `en,zh,ms,ta,bn,tl,id` are selectable. Unsupported predictions or score <0.75 offer manual selection/retry; score is not calibrated confidence. Manual choice works without inference. Persist the confirmed language through R1's session port using compare-and-set revision; detection alone never persists a language or advances the questionnaire. Once confirmed, do not rerun LID for every answer. R1 must explicitly invalidate pending prompts/interpretations if a later manual language change is allowed; never reuse a confirmation rendered in the old language.

## 6. Data representation and compatibility

Preserve versioned questionnaire IDs, question types (`free_text`, `integer`, `boolean`, `single_choice`, `rating`), required/completeness rules, localized `text`, `clarification`, `audio`, `clarification_audio` maps and canonical option IDs. Extend language maps to seven; do not invent reviewed translations. R5 owns reviewed values and template versions.

Retain existing tables/fields: `sessions(id, survey_id, survey_version, language, status, current_index, created_at, completed_at)`, `answers(id, session_id, question_id, request_id, transcript, answer_en, value, status, created_at)`, `turns`, `prompts`, `summaries`. Retain unique `(session_id, question_id)` and `(session_id, request_id)` and transactional save/progress. R5 will supply **additive** migrations; none are implemented in R2-04.

Keep distinct records for original native transcript, English translation, provisional interpretation and patient-confirmed answer. Legacy `transcript` remains the native transcript alias; `answer_en` in a final answer must represent the patient-confirmed interpretation, not an unsaved draft. Proposed additions:

- Session: `language_revision`, `language_confirmation_source`, `language_confirmed_at`.
- Pending answer/turn: ID, question/request IDs, revision, original/translation texts, proposed fields, uncertainty, validation issues, clarification count, localized confirmation text/template version and pending state. Drafts may be persisted for recovery but are never presented as confirmed answers.
- Final answer: confirmation state/revision/action/time and exact confirmed fields, source draft/turn links; separate `paramedic_verification_status` (`not_reviewed`, `verified`, `needs_correction`), reviewer/time and corrections. Patient confirmation is not paramedic verification.
- Structured fields: `{value, evidence, assertion}` with `present | absent | unknown | declined | insufficient_detail`; `not_asked`/`skipped` are separate questionnaire states. Keep medication **class/form**, **specific name**, **dose amount/unit**, **frequency**, **time** and **explicit uncertainty** separate. A known tablet form must not imply a known medicine name. Missing dose is not zero; unknown is not absence. Never silently normalize a medicine name or dose into a different asserted value.
- Summary method is `template` for all new summaries; retain historical `model` values for compatibility. Distinguish patient-confirmed, unresolved and paramedic-verified information. Unconfirmed drafts appear separately, clearly labelled, never as established facts.

Critical medicines, doses, allergies and other safety-sensitive facts require paramedic verification. Validation and patient confirmation alone do not establish clinical truth. Do not retain raw recordings by default; delete temporary files on success and error. Transcript retention requires consent; no health text in logs. Restrict session access by opaque session token; use admin authentication/RLS for dashboard reads.

## 7. API contracts and additive changes

R1 owns all routes and session authorization. R2-04 implements injectable services/ports only, not new public routes. Keep existing paths and response keys:

| Endpoint | Existing request / response retained |
| --- | --- |
| `GET /health` | Existing local health remains; readiness fields are future additive metadata |
| `POST /sessions` | `{survey_id, consent:true}` → `{session_id, session_token}` |
| `POST /sessions/{id}/detect-language` | Multipart `audio` → `{language, score, needs_confirmation}` |
| `POST /sessions/{id}/confirm-language` | `{language}` → `{language, question}` |
| `GET /sessions/{id}` | `{language, status, question, progress}` |
| `POST /sessions/{id}/answers` | Multipart `audio, question_id, request_id` → `{status, answer_en, next_question, reply, progress}` |
| `GET /sessions/{id}/prompts/{prompt_id}/audio` | Authorized MP3 with reviewed fallback |
| `POST /sessions/{id}/summary` | `{status, summary_en, method}`; completed sessions only |
| `GET /admin/responses` | Authorized paginated responses and summaries |

Keep `question`/`next_question` = `{id,text,type,reply}` or null; `reply` = `{text,language,prompt_id,audio_url,fallback_audio_url}`. Proxy remains same-origin and authenticated. Never accept arbitrary client TTS prompts. Existing answer statuses `saved`, `retry`, `clarify`, `unresolved` remain; **add `pending_confirmation` and `rejected`**. This enum extension requires coordinated R1/R3 client handling before integration; legacy clients must not automatically treat a candidate as saved.

Additive fields/interfaces to agree in R1-01:

1. Detection adds `supported`, `needs_manual_selection`, `language_revision` and `detected_label`. `needs_confirmation` is always true. Confirmation adds optional `expected_language_revision` and `source` (`detected`/`manual`); omission is allowed only for the initial unconfirmed revision 0. Return confirmed `language_revision` in confirmation/session responses. R2's `SessionLanguageStore.get_language_state` / `compare_and_set_language` persists `sessions.language`; a stale revision returns 409. R1 supplies session authorization and the `question` projection.
2. Answer response adds `pending_answer:{id,revision,question_id,native_transcript,english_translation,provisional_interpretation,confirmation_text,confirmation_state,validation_issues}`. Before a decision, `next_question=null`, progress unchanged; `answer_en` is explicitly provisional until status `saved`.
3. Planned `POST /sessions/{id}/answers/{pending_id}/confirm`: `{revision,request_id,action}`; action `confirm|reject|unsure|skip|decline|unresolved`. Authorize and atomically compare exact pending revision, apply action, save eligible patient-confirmed data/state and advance at most once. `unsure` preserves uncertainty and can remain unresolved; never converts to clinical verification.
4. Planned `POST /sessions/{id}/answers/{pending_id}/corrections`: `{revision,request_id,native_text?,structured_correction?}`; creates an unconfirmed new revision, validates and presents it again. Voice re-recording uses the existing audio-answer path with additive pending ID/revision. No silent confirmation of edited fields.
5. GET session adds exact pending draft/reply and confirmation state for reconnect. R5 dashboard distinguishes draft, patient-confirmed and paramedic-verified data.
6. A patient can skip/decline or request human review before recording: planned `POST /sessions/{id}/questions/{question_id}/decision` accepts `{question_revision,request_id,action:skip|decline|unresolved}`. R1 validates the active question/revision and policy, records only that explicit state, and advances atomically when allowed; no fabricated audio or AI interpretation is required.

HTTP mapping: 413 oversized upload, 415 unsupported MIME/container/codec, 422 invalid/short/long/silent/corrupt audio or invalid language, 409 stale language/answer revision or question, 429 busy, 503 unavailable decoder/model. No error advances progress. Route and proxy request limits must apply **before** materializing a large upload; R2's byte-limit check is a second boundary.

**Internal AI service vs public API.** The endpoints above are R1's **public application API** (browser → Next.js proxy → FastAPI). R2-07 adds a separate **internal AI service** (`/v1/...` on the Modal `voice-ai-service` app) that only R1's backend calls, with a server-side bearer token. Internal endpoints never replace, extend or proxy-expose the public routes; R1 maps internal results into the public shapes above (for example, an internal `provisional` result becomes a public `pending_confirmation` answer with `pending_answer`). The internal contract, OpenAPI spec, Python client and fixtures are defined in [R2_INTEGRATION.md](R2_INTEGRATION.md). Internal HTTP codes follow the mapping above, except 409 (R2 holds no revisions; R1 detects staleness from echoed revisions).

## 8. Modal, dependencies and cost

Final planned deployment retains one L4, CPU 4, memory 16,384 MiB, min containers 0, max 1, scaledown 60 s. Whisper FP16 and Qwen 4B Q8 fit together in the measured B environment; actual final integration still needs profiling. Reuse existing image/locks/Volume and server-only Modal secrets `azure-speech`, `azure-translator`. Future FastAPI/Supabase/Next.js credentials and proxy tokens remain server-only. Existing `MERALION_URL` is historical; a future Qwen adapter should use a neutral local LLM endpoint setting without changing deployed defaults in R2-04.

R2-04 real-adapter checks are CPU-only, use cached weights and existing fictional audio. The R2-04 check used no GPU; R2-05 used one bounded two-clip L4 integration smoke and shut it down. No model download, subscription upgrade or production deployment. Do not run historical download/comparison entrypoints.

The owner approved R2-07 as a **standalone internal deployment** independent of unfinished R1/R3/R5 work. It keeps the planned GPU worker configuration (L4, 4 CPU, 16 GiB, min 0, max 1, scaledown 60 s) and adds a separate CPU gateway (2 CPU, 4 GiB, min 0, max 1, scaledown 60 s) so CPU capabilities never start the GPU. New server-only secret: `voice-ai-service-auth` (`AI_SERVICE_TOKEN`). The public application deployment (FastAPI routes, Vercel proxy, Supabase) remains R1/R3/R5 work and is not part of R2-07.

Budget planning retains scale-to-zero and daily usage checks. Previous C estimates/results remain historical. Report new CPU-test cost separately; no zero-cost guarantee from credits. Avoid keepalive and stop temporary apps. Retained cached weights can continue to incur storage cost.

## 9. Checkpoint dependencies and acceptance

Preserve all five roles and checkpoint IDs in TEAM_PLAN. R2-03 is closed as a completed failed autonomous experiment, not a medical-quality pass. The owner selected a patient-confirmed architecture; no further model search.

- **R2-04, prior work:** reusable bounded audio normalization and cached CPU SpeechBrain; detected language/score; explicit/manual language confirmation and compare-and-set persistence port; standalone tests with mock session dependency. Real codec and cached-model CPU smoke evidence is distinct from actual browser/device and real-speaker QA.
- R1-01 agrees additive confirmation/revision contracts with R2/R3/R5; R1-02/03/06 implement state, bounded clarification and atomic confirmed save. R2-04 may use mocks until those interfaces exist.
- R2-05 implements the chosen Whisper→Translator→Qwen4B provisional adapter; depends on R2-04, R1-01 and draft R5 field definitions. Its adapters and tests are complete pending review; R1/R5 integration remains. R2-06 provides the Azure TTS adapter. R2-07 deploys these as a standalone internal AI service usable before R1's orchestration exists; R1's public API, confirmation transactions and persistence integrate against it later through R2_INTEGRATION.md.
- **Rules for remaining R2 checkpoints.** Every remaining R2 checkpoint must update [R2_INTEGRATION.md](R2_INTEGRATION.md), the OpenAPI spec and fixtures whenever an internal interface or behaviour changes, and must keep the contract tests passing.
  - **R2-08 (performance):** optimisation must preserve the existing internal service contracts (paths, request/response schemas, status values, error codes, HTTP mapping and authentication) so teammates do not rewrite integrations. Changes must be additive and backward compatible; any unavoidable break requires a new versioned path (`/v2`) alongside `/v1` and teammate agreement.
  - **R2-09 (validation and clarification):** logic must be reusable and independently testable using injected questionnaire definitions and mocked session context; no questionnaire wording or session state hardcoded. R2 may propose validation results and reviewed clarification selections; **R1 retains ownership of session progression, confirmation transactions and persistence**, and R5 of reviewed wording.
- R3-05/R4-02/04 cover native interpretation display, accessible decision/correction controls and honest pending/saved states. R5-02 reviews seven-language wording; R5-04/05/06 handle confirmation provenance, verification and deterministic summaries.
- G2/G3 must test rejecting a wrong interpretation, correcting it, stale confirmations, unsure/skip/decline, failed persistence, idempotency and reconnect. G4 evaluates actual conversational performance per language; API acceptance alone never grants advertised support.

Engineering targets remain LID ≥90% and warm ≤2 s, meaningful fact preservation ≥90%, no invented accepted facts, warm processing median optimisation ≤2.5 s, answer-to-playback median ≤3/P95 ≤6 s and template summary ≤10 s. Measure components, cold start and total separately; confirmation time is a separate patient interaction. Failed model targets remain disclosed; adding confirmation does not erase them or certify clinical safety.

## 10. Deterministic clarification, confirmation and summary

Python assesses required fields for the current question. A short complete answer is not vague. For genuinely missing information, select a reviewed question-specific local-language template; at most **one semantic clarification per question**. Recording/transport retries are separate and capped. Do not repeatedly ask for information explicitly unknown or declined. Still incomplete/conflicting → manual correction or unresolved paramedic review. Preserve supported earlier facts without fabricating merges.

For tablets every morning with missing name/dose, retain class/form=tablets, name/dose=not provided, frequency=every morning. Ask the reviewed medication-name question, then confirm the assembled interpretation or flag unresolved if necessary. Confirmation is a correctness decision, not another unlimited semantic follow-up loop.

R5 owns reviewed labels/templates for structured values. Azure may back-translate free text, but display/speak it as a proposed interpretation. Cache only standard server-approved prompts; keep personalized confirmation text scoped to its session/revision. Never confirm based on TTS playback completion. Touch controls remain available after playback or playback failure.

At completion, deterministic Python templates generate an English history from patient-confirmed answers, reported negatives, explicit uncertainty and unresolved fields. No LLM summary or fallback. Label drafts separately and show paramedic verification status independently. A partial record must remain reviewable if the interview stops. Summary failure must not discard answers.

## 11. References and boundaries

- [SpeechBrain VoxLingua107](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa), [pinned inference API](https://speechbrain.readthedocs.io/en/v1.0.3/API/speechbrain.inference.classifiers.html)
- [Whisper conversion](https://huggingface.co/Systran/faster-whisper-large-v3), [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [Qwen4B official model](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [cached Q8 conversion](https://huggingface.co/ggml-org/Qwen3-4B-Instruct-2507-Q8_0-GGUF)
- [Translator v3](https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/reference/v3/translate), [Azure TTS](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech)
- [FFmpeg](https://ffmpeg.org/ffmpeg.html), [MediaRecorder MIME negotiation](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder/isTypeSupported_static)
- [Modal](https://modal.com/docs), [Supabase](https://supabase.com/docs/guides/local-development), [Next.js structure](https://nextjs.org/docs/app/getting-started/project-structure), [FastAPI structure](https://fastapi.tiangolo.com/tutorial/bigger-applications/)

No clinical use is validated by this plan. Do not diagnose, prescribe, triage, infer missing facts or delay urgent care. Keep credentials, weights and recordings out of Git; retain benchmark evidence and historical model experiments unchanged. Stop after R2-07 for owner review; R2-08 and R2-09 are not started.
