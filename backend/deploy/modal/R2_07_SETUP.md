# R2-07 — Standalone internal AI service and integration readiness

**Deployed and ready for review, 8 December 2026.** R2-07 only. R2-08 and R2-09 are
not started. No model download, new model, subscription or public production
deployment. Teammate integration reference: [R2_INTEGRATION.md](../../../R2_INTEGRATION.md).

## Deployment

| Item | Value |
| --- | --- |
| Modal workspace / environment / app | `kang889` / `main` / `voice-ai-service` (app ID `ap-PNTYSOIhIkfqNmCkyV8IAA`) |
| URL | `https://kang889--voice-ai-service.us-east.modal.run` |
| Gateway (FastAPI, CPU) | 2 CPU, 4 GiB, no GPU, min 0, max 1, scaledown 60 s, 16 concurrent inputs, timeout 150 s |
| GPU worker | NVIDIA L4, 4 CPU, 16 GiB, min 0, max 1, scaledown 60 s, one input at a time, startup timeout 300 s, retries 0 |
| Secrets | `azure-translator`, `azure-speech` (existing); `voice-ai-service-auth` (`AI_SERVICE_TOKEN`, new) |
| Images | Existing `modal_app.runtime_image` + hash-locked layers: `requirements-service.lock` (gateway), `requirements-whisper.lock` (GPU, identical to R2-05) |
| Weights | Existing `voice-survey-models` Volume at `/models`; verified pins; offline; no downloads |

The deployment is **left available** for teammate integration, scaled to zero.

Deploy or redeploy from `backend/`:

```powershell
$env:PYTHONUTF8 = '1'
uv run modal deploy deploy/modal/ai_service.py -e main
```

Stop it (only when integration no longer needs it):
`uv run modal app stop voice-ai-service -e main --yes`.

## Files

| File | Responsibility |
| --- | --- |
| `app/service/schemas.py` | Pydantic v1 request/response models; questionnaire, session and field definitions are inputs |
| `app/service/api.py` | `create_app(backends, settings)`: pure-ASGI `Guard` (request ID, bearer auth and 4.2 MB body bound before parsing), concurrency gates (GPU 1 / CPU 2 / network 8, busy → 429), deadlines, error envelope, routes, OpenAPI generation |
| `app/service/backends.py` | `CpuBackends` (audio, lazy once-per-worker SpeechBrain, Translator, TTS, readiness) with an injected `gpu`; `GpuInferenceLogic` (resident runtime, self-restart, picklable envelopes); `unwrap` |
| `app/service/errors.py` | One mapping from adapter exceptions to HTTP status, safe code and `retryable` |
| `app/service/client.py` | Stdlib-only R1 client (`http.client`, no redirects, bounded retries) |
| `app/service/export_openapi.py` | Regenerates `integration/r2/openapi.json` |
| `deploy/modal/ai_service.py` | Modal app: `gateway` ASGI function and `GpuWorker` class |
| `deploy/modal/ai_service_verify.py` | Local bounded verification of the deployed service |
| `deploy/modal/requirements-service.{in,constraints,lock}` | FastAPI 0.165.2 hash lock for Python 3.11, constrained to the model lock's `typing-extensions==4.16.0` and `idna==3.21` |
| `integration/r2/openapi.json`, `integration/r2/build_fixtures.py`, `integration/r2/fixtures/` | Contract artifacts |
| `tests/test_ai_service.py`, `tests/test_ai_client.py` | Contract, auth, bounds, mocked-dependency and client tests |

## Section 1 review of R2-04 to R2-06

Reviewed against the modularity requirements (clear interfaces, inference
independent of persistence/UI/sessions, injected questionnaire definitions,
dependency injection, unchanged shared contracts, consistent codes and errors).

| Area | Finding | Action |
| --- | --- | --- |
| `audio.py`, `language_id.py` (R2-04) | Injectable limits, classifier and session port; no persistence or UI | None |
| `whisper.py`, `translator.py`, `qwen.py`, `pipeline.py`, `types.py` (R2-05) | Question definitions injected via `QuestionContext`; no persistence, confirmation or progression; never-confirmed flags | None |
| `runtime.py` (R2-05) | A Whisper/Qwen timeout deliberately kills that process, but nothing detected the dead runtime, so a long-lived worker would keep failing | **Added** `healthy()` and `restart()`; the GPU worker restarts on the next request |
| `tts.py` (R2-06) | Token-exchange network errors escaped as raw `TimeoutError`/`OSError` instead of safe codes | **Fixed**: mapped to `tts_timeout` / `tts_request_failed`; regression test added |
| `tts.py` (R2-06) | Cache keyed only by `prompt_id`; revised wording under the same ID would replay stale audio | **Fixed**: key includes a SHA-256 of the text; test added |
| Error types | Adapters raise `AudioError`, `LanguageIdUnavailable` and `InferenceFailure` with differing fields | Kept unchanged (no breaking change); normalized once in `app/service/errors.py` |
| Shared contracts | `app/main.py` and BUILD §7 public routes untouched | None; internal service is separate |

All previously existing tests still pass unchanged.

## Design decisions

- **CPU work never starts the GPU.** Audio validation, language ID, translation,
  TTS and default readiness run in the gateway. Combined inference validates and
  normalizes audio on CPU first, so bad uploads are rejected without a GPU start.
- **Auth before body.** The ASGI guard rejects missing or wrong tokens (constant-time
  compare) before reading the body, so unauthenticated callers cannot make the
  service buffer or decode uploads. It fails closed if no token is configured.
- **No queueing on the GPU.** One slot; a second request gets `429 gpu_busy`
  instead of waiting behind a running inference.
- **Envelopes across Modal.** GPU methods return `{"ok", "result"|"error"}` because
  `InferenceFailure`'s keyword-only fields do not survive pickling.
- **Self-healing worker.** Startup failure is recorded instead of raised (avoids a
  container crash loop); each request retries startup once, and a dead model process
  triggers a restart.
- **JSON + base64 audio** keeps the internal contract schema-validated without a
  multipart dependency; it adds about 33 % upload size (R2-08 may add an additive
  binary variant).
- **No PHI in errors or logs.** Validation errors list locations only; unexpected
  exceptions return an opaque `internal_error`.

## Verification and actual results

**Local:** 146/146 tests pass (95 prior + 2 new R2-06 regressions + 41 service +
8 client). Ruff check passes for `app model_runtime benchmarks deploy/modal tests
integration`; new and changed files are Ruff-formatted. Tests drive the real ASGI
app with a stdlib harness, real `CpuBackends`, real `GpuInferenceLogic` and
`ProvisionalInferenceService` with mocked model/provider adapters. A contract test
fails if the committed OpenAPI or fixtures drift from the implementation.

```powershell
uv run python -m unittest discover -s tests -q
uv run ruff check app model_runtime benchmarks deploy/modal tests integration
```

**Deployed** (`ai_service_verify.py`, two existing fictional fixtures
`en_medication.wav` and `zh_allergy.wav`, SHA-checked against the R2-03 manifest):

- All 5 unauthorized probes (no token, wrong token, `/v1/answers/infer`, `/v1/tts`,
  unknown path) → **401 `unauthorized`** with `WWW-Authenticate: Bearer`.
- Default readiness `ready`, GPU `not_checked`: no GPU started by CPU calls.
- Language ID: zh 0.99997 (no manual selection); **en 0.662 → manual selection
  requested** (below the 0.75 threshold, behaving as designed). Both require
  confirmation.
- Translation zh→en `I'm allergic to penicillin, so I get a rash.`; en→zh
  `你报告了对青霉素过敏。是这样吗？` (unreviewed).
- TTS zh: 15,840-byte MP3 (`fff3` frame sync); repeat served from cache
  (`X-TTS-Cached: true`); unsupported language → 422.
- Combined inference: en → metformin / 500 mg / twice a day; zh → `我对青霉素过敏,会起皮疹。`
  → penicillin / a rash. All `provisional`, no issues, `patient_confirmed:false`,
  `accepted_record:false`. Transcribe-only and interpret-only also succeeded.

| Latency (single observations) | Client (Singapore → us-east) | Server |
| --- | --- | --- |
| Gateway cold start (`/v1/health`) | 6.12 s | — |
| First language ID (includes SpeechBrain load) | 10.01 s | — |
| Warm language ID | 1.96 s | — |
| TTS uncached / cached | 3.37 s / 1.31 s | 2.15 s / 0 s |
| **Combined inference, GPU cold** (en) | **24.11 s** | 4.20 s inference; models 12.34 s |
| **Combined inference, warm** (zh / en) | **5.47 s / 6.04 s** | 2.94 s / 3.33 s |
| Transcribe warm / interpret warm | 2.93 s / 4.08 s | 0.46 s / — |

The 1.3–2.7 s client overhead comes from the `us-east` region, a new TLS connection
per request and base64 upload; it is the main R2-08 target besides cold start.
These are not a benchmark or a latency-target pass.

**Scale-to-zero:** two containers (gateway and GPU) immediately after the run;
**zero containers** after 150 s idle. App remains `deployed` with 0 tasks.

**Cleanup:** no temporary R2-07 test app was created (verification is a local
script). The first deploy was rejected by Modal before any container started (web
functions reject `retries`); fixed. The leftover ephemeral R2-06 smoke app
`ap-7HfpwX5S92mbJpaHAGPffq` was stopped. Estimated compute for the verification:
about **US$0.044** (upper-bound container lifetimes at public rates; not an invoice).

Evidence: [R2_07_EVIDENCE.json](R2_07_EVIDENCE.json). Raw local report (gitignored):
`.cache/r2-07/verify.json`. Rerunning verification costs a GPU cold start; it is not
required for review.

## Outstanding integration dependencies

- **R1:** public routes, session authorization, current-question projection,
  pending revisions, confirmation transactions, idempotent persistence and
  progression; holding `AI_SERVICE_TOKEN` server-side; GPU warm-up on language
  confirmation; handling 429/5xx as public `retry`.
- **R3:** MediaRecorder negotiation and device QA; playback and text fallback
  through R1's API; using public-mock fixtures until R1-01.
- **R4:** implementing the proposed state-to-animation mapping.
- **R5:** reviewed questionnaire definitions (field names, descriptions, roles),
  stable prompt IDs, seven-language reviewed wording, completeness rules and storage.
- **Not verified:** real-speaker or browser recordings, multi-patient concurrency
  beyond the 429 unit test, deadline-cancellation of a live GPU call, and
  fluent-speaker review of voices and back-translations.

**R2-07 is ready for review. Stop before R2-08.**
