# R2-05 — Provisional inference adapters

**Implemented and ready for review, 8 December 2026.** No public API, persistence,
confirmation UI, TTS, deployment or R2-06–R2-09 was implemented. The final approved
stack is used; no additional model download or model-selection benchmark.

## Files and interfaces

All new reusable code is under `backend/app/inference/`:

| File | Interface / responsibility |
| --- | --- |
| `types.py` | Internal `ExpectedField`, `QuestionContext`, stage/result types and safe error codes. No frontend-facing schema changes. |
| `whisper.py` | `WhisperAdapter.transcribe(normalized_audio, confirmed_language) -> TextResult`; persistent `WhisperProcess` owns killable native ASR worker. |
| `translator.py` | `AzureTranslatorAdapter.to_english(native_text, language)` and `.to_native(english_text, language) -> TranslationResult`. |
| `qwen.py` | `QwenInterpretationAdapter.interpret(english_text, question) -> InterpretationResult`; bounded local `LlamaChatClient`. |
| `pipeline.py` | `ProvisionalInferenceService.process(audio, confirmed_session, question) -> PipelineResult`. No save, confirmation decision, follow-up generation or questionnaire advancement. |
| `runtime.py` | Explicit `CachedInferenceRuntime` context manager for the existing cached Whisper/Qwen4B pair; not a Modal deployment. |

Other additions: `tests/test_inference_adapters.py`, temporary integration
entrypoint `deploy/modal/inference_adapter_smoke.py`, and
[portable actual evidence](R2_05_EVIDENCE.json).

Example internal use, from an authorized R1 worker:

```python
from app.inference.runtime import CachedInferenceRuntime
from app.inference.types import ExpectedField, QuestionContext

question = QuestionContext('medicines', 'Which medicine, dose and frequency?', (
    ExpectedField('medication_class', 'Reported class or form', 'medication_class'),
    ExpectedField('medication_name', 'Specific medicine name', 'medication_name'),
    ExpectedField('dosage', 'Amount with measurement unit', 'dose'),
    ExpectedField('frequency', 'How often used', 'frequency'),
))
# Start once per inference worker, reuse the service for answers, close at exit.
with CachedInferenceRuntime() as runtime:
    candidate = runtime.service.process(normalized_audio, confirmed_session, question)
    # R1 presents a pending interpretation; never map this directly to saved.
```

`normalized_audio` is R2-04's `NormalizedAudio`; `confirmed_session` is its
`SessionLanguageState` loaded by R1 after authorization/consent, with supported
language and revision ≥1. Detection alone is insufficient. R1 must recheck the
current language/question revision before persisting a pending candidate, then
bind patient decisions to its own exact pending-answer ID/revision.

## Behavior and reuse

Whisper reuses Large V3 FP16, faster-whisper 1.2.1/CTranslate2 4.6.0, local cached
files and prior settings: CUDA `float16`, beam 5, native `transcribe`, confirmed
language, independent request contexts, no VAD/hotwords/reference prompt. Empty
audio, silent input, empty transcript, failures and timeout have explicit errors;
there is no invented transcript. Available segment/timing/log-probability metadata
is returned. Language probability with a supplied language is not an independent
LID confidence measurement.

The model loads **once into a persistent spawned process**. Its lazy segment
generator is fully consumed there. A 30-second inference wait expiry terminates
the worker instead of leaving inference in an abandoned thread; explicit runtime
restart is needed afterward. Concurrent worker calls report busy. Startup wait is
120 seconds. R1 must serialize requests or return busy; do not run blocking model
work on FastAPI's async event loop.

Azure native→English directly wraps the **unchanged tested R2-03C Translator
client**. Reverse translation reuses its endpoint allowlist, validated key/region
configuration, language map and REST request pattern with `from=en,to=<native>`.
Both directions preserve original input, explicitly map `zh→zh-Hans`, `tl→fil`,
and support `en/ms/ta/bn/id`. English bypass requires no secret/network call.
Credentials are loaded lazily from the existing `azure-translator` secret.
There are no retries, fallback translations, logged secrets or error bodies.
HTTP failures, empty/wrong-target results and timeouts are failures. Forward and
reverse HTTP socket timeouts default to 12 s; these are not a whole-system deadline.
Inputs are bounded at 4,000 characters. Reverse text is provisional confirmation
wording, not proof of correctness and not TTS.

Qwen defaults to **Qwen3-4B-Instruct-2507 Q8_0**, immutable revision
`e6f794d44f9395d0184a966c27b5ae99ea356fcb`. Whisper revision remains
`edaa852ec7e145841d8ffdb056a99866b5f0a478`; llama.cpp remains b8762
`073bb2c20b5b2c919469653214aaa1a9895816a2`. The existing B manifest, pin files,
hash-pinned dependency image and `/models` Volume are reused. Startup checks the
verified manifest/file sizes and GGUF signature; download-time SHA verification
is not repeated on each startup. No downloader is called. Model alias/pin-key
configuration is explicit for future approved reuse; changing an adapter alias
does not load weights or start another model. Only the default pair was tested.

The Qwen adapter reuses the benchmark's constrained field schema/assertion enum,
sampling constants, strict duplicate-key parser and number/normalization helpers.
Benchmark source and frozen results remain unchanged. New role-aware instructions
separate known medication class/form from unknown specific name, dose and frequency.
Question and role/field descriptions accompany only the current English answer;
no gold reference, unrestricted summary or follow-up request is sent. Thinking
is disabled and observed thinking output is rejected. Temperature 0, seed 42,
max 512 output tokens, context 4096/one server slot, prompt caching disabled.
Token-limit/incomplete, fenced, malformed, duplicate-key or wrong-shape output
is unresolved, never silently repaired/retried.

Source-relative checks flag invented evidence/values, partial or silently corrected
medicine names, explicit negative vs present conflicts (including evidence clipped
to omit source negation), unknown/absent/missing/refusal confusion, missing units,
dose/frequency confusion and lost event uncertainty. Raw proposed values are
retained and flagged rather than rewritten. These conservative heuristics can
reject valid paraphrases and miss semantic errors; they do not establish medical
truth or catch a fact already corrupted by ASR/translation. **All results remain
provisional and need patient confirmation; critical facts need paramedic review.**

Managed Qwen timeout closes its HTTP connection and stops the owned llama-server,
releasing its VRAM. For an externally owned server, the injectable client timeout
callback must implement the appropriate cancellation/lifecycle policy; disconnect
alone is not claimed to guarantee cancellation. Neither model silently restarts
or downloads weights per answer. Context cleanup terminates both processes.

## Returned states and integration dependencies

`PipelineResult` preserves native transcript, English translation, structured
fields/evidence, explicit uncertainty, validation issues, component/total seconds,
inference metadata, session/language revision and question ID. Its serialized
flags are always `requires_confirmation=true`, `patient_confirmed=false`,
`accepted_record=false`. There is no write-capable dependency in this service.

- `provisional`: a shaped candidate exists without flagged source-check problems;
  not a complete/accurate/confirmed answer guarantee.
- `unresolved`: empty transcript, malformed/truncated/thinking output, missing
  expected details or flagged evidence/assertion issues. Any shaped candidate is
  retained for manual review, never promoted to confirmed.
- `error`: model/transport/configuration/timeouts or unconfirmed session. Preserve
  successful earlier representations; do not invent the missing later stage.

These are **internal service states**, not replacements for shared endpoint enums.
R1 maps them into existing retry/unresolved or documented pending-confirmation
responses, owns authorization, deadlines/backpressure, reviewed clarification,
pending revisions, corrections and save/progress transactions. A valid explicit
unknown or declined field is distinct from missing information; R1/R5's
question-specific rules decide whether to ask/advance after the patient decision.
No R2-06 TTS or confirmation UI is included.

R5 must provide reviewed field names/descriptions/roles and decide required
details. Field values currently use bounded strings/null; medication name,
class/form, dose-with-unit and frequency are separate fields, not a complete
multi-medication database schema. If amount/unit need separate typed storage,
R1/R5 must agree an explicit reviewed adapter; this service does not silently
coerce or correct doses. R3/R4 consume R1's authorized pending revision/confirmation
interface. R5 owns durable drafts/confirmed records, verification and summaries.

## Verification and actual smoke results

**75/75 local tests passed, including 25 new R2-05 tests**; all prior R2-03/B/C
and R2-04 regressions passed. Ruff lint/format checks passed. New tests mock
inference/HTTP dependencies and cover success, empty audio/transcript, failure,
Whisper worker timeout termination, English bypass, six non-English mappings,
reverse timeout/wrong target, malformed/duplicate JSON, truncation/thinking,
negative/unknown/declined/missing states, dose/name safeguards, preserved native
text after translation failure and never-confirmed serialization.

One temporary L4 run used **two unchanged existing fictional Azure TTS clips**,
not new recordings or an accuracy benchmark:

| Fixture | Actual outcome | Whisper / Translator / Qwen / total, s |
| --- | --- | --- |
| English medication | “I take metformin, 500 mg, twice a day.” → separate name/dose/frequency; provisional; English bypass | 1.706 / 0 / 3.030 / 4.736 |
| Mandarin allergy | `我对青霉素过敏,会起皮疹。` → “I'm allergic to penicillin, so I get a rash.” → penicillin/rash; provisional | 0.559 / 0.977 / 1.801 / 3.337 |

Both structured responses finished normally without thinking output or source
issues. Neither was accepted/saved/confirmed. Mandarin forward translation was
HTTP 200; reverse confirmation translation also HTTP 200 in **0.861 s**:
`你报告了对青霉素过敏。是这样吗？`. This reverse wording is not independently reviewed.
Cached model startup **15.448 s**. Both models were resident simultaneously;
device memory at the probe was **9,490 MiB** (not peak VRAM or a RAM benchmark).
These two selected clips do not change the previous failed medical-quality gates
or establish seven-language/conversational accuracy or a latency target pass.

App `ap-Hb52X33ROzsz6Jc4IveplA` is **stopped, 0 tasks**; evidence includes exact
start/stop and a configured-resource compute estimate. Both model processes
closed in `finally`. Durable fictional result `/models/r2-05-smoke.json` and
portable JSON retain evidence without weights, audio or secrets. Final extra
source-boundary checks were replayed offline against those saved outputs; no
additional GPU requests were made.

From `backend`, offline verification:

```powershell
uv sync --locked
uv run python -m unittest discover -s tests -q
uv run ruff check app model_runtime benchmarks deploy/modal tests
uv run ruff format --check app/inference tests/test_inference_adapters.py deploy/modal/inference_adapter_smoke.py
```

The integration entrypoint has already run successfully. Its fixed two-clip
scope, single L4, timeout 180 s, min 0/max 1 and short 2 s experimental scaledown
do not configure/deploy the eventual production app. Reproducing it consumes
cloud resources; it is unnecessary for this completed handoff. No dependency
or shared API contract changes were required. **R2-05 is ready for review;
stop before R2-06.**
