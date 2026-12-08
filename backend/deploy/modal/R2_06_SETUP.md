# R2-06 — Azure Speech TTS adapter and reviewed audio fallback

**Implemented and ready for review, 8 December 2026.** R2-06 only. No public API
route, persistence, confirmation UI, production deployment or R2-07–R2-09 work was
added. No new model, subscription, GPU or model-selection benchmark. The adapter
reuses the existing `azure-speech` Modal secret (`SPEECH_KEY`, `SPEECH_REGION`) and
the REST synthesis pattern already verified in R2-01/R2-03.

## Files and interfaces

| File | Interface / responsibility |
| --- | --- |
| `app/inference/tts.py` | `AzureTtsAdapter.synthesize(text, language, kind, *, prompt_id)` returns `SpeechAudio`; `AzureSpeechClient` performs token exchange and SSML synthesis; `VOICES` is the explicit language→voice map; `_PromptCache` bounds static-prompt reuse. |
| `tests/test_tts_adapter.py` | 20 standalone unit tests with mocked Azure responses; no network, credentials, GPU or deployment. |
| `deploy/modal/tts_adapter_smoke.py` | One-shot CPU-only Modal entrypoint that drives the real adapter against Azure using fictional prompts for all seven languages. |
| `deploy/modal/R2_06_EVIDENCE.json` | Portable sanitized smoke evidence (no audio bytes, no secrets). |

Speech synthesis and translation stay **separate**. This adapter accepts
native-language text and returns audio; it never translates. R1 obtains reviewed
or confirmation text (for confirmation wording it may use R2-05's
`AzureTranslatorAdapter.to_native`, a distinct component) and then calls this
adapter only to speak the already-prepared native text.

### Example use, from an authorized R1 worker

```python
from app.inference.tts import AzureTtsAdapter

tts = AzureTtsAdapter()  # Create once; reuse across requests.

# Static reviewed questionnaire prompt — cacheable by its stable prompt_id.
spoken = tts.synthesize(
    "您今天主要有什么不舒服？", "zh", "questionnaire", prompt_id="chief_complaint"
)
# spoken.audio: MP3 bytes; spoken.content_type: "audio/mpeg".
# On InferenceFailure, keep the displayed text and skip playback.
```

`language` is the patient's **confirmed** language code (`en`, `zh`, `ms`, `ta`,
`bn`, `tl`, `id`); detection alone is insufficient. `kind` is one of
`questionnaire`, `confirmation`, `clarification`. Only `questionnaire` prompts with
a stable `prompt_id` are cached; patient-specific confirmation/clarification audio
is never cached.

## Configuration and voices

- Credentials are loaded lazily from the environment the `azure-speech` secret
  provides: `SPEECH_KEY` and `SPEECH_REGION`. They are never logged, returned or
  placed in audio metadata. The region is validated against `[a-z][a-z0-9-]{0,63}`.
- A short-lived Azure token is fetched via the STS `issueToken` endpoint and reused
  until a conservative TTL expires (default 540 s); a 401/403 clears it to force
  re-auth. Synthesis POSTs SSML to `/cognitiveservices/v1`.
- Output format is `audio-24khz-48kbitrate-mono-mp3`, returned with content-type
  `audio/mpeg` for direct browser playback. (Earlier benchmark fixtures used WAV;
  MP3 is chosen here for browser delivery and smaller payloads.)
- Explicit language→voice map (`VOICES`):

  | Language | Code | Voice | Locale |
  | --- | --- | --- | --- |
  | English | `en` | `en-SG-LunaNeural` | `en-SG` |
  | Mandarin | `zh` | `zh-CN-XiaoxiaoNeural` | `zh-CN` |
  | Malay | `ms` | `ms-MY-YasminNeural` | `ms-MY` |
  | Tamil | `ta` | `ta-SG-VenbaNeural` | `ta-SG` |
  | Bengali | `bn` | `bn-IN-TanishaaNeural` | `bn-IN` |
  | Tagalog | `tl` | `fil-PH-BlessicaNeural` | `fil-PH` |
  | Indonesian | `id` | `id-ID-GadisNeural` | `id-ID` |

  The en/zh/ms/ta voices are the ones already verified in the R2-01 smoke. The
  bn/tl/id voices are documented GA neural voices; they were **confirmed available
  and synthesized successfully in this R2-06 smoke** (see below), but still need
  fluent-speaker listening review before any clinical use.

## Bounds, timeouts and error handling

- Input text is bounded (`MAX_TEXT_LENGTH` 1000 characters); empty/whitespace text
  is rejected before any network call. Unsupported languages and unknown message
  kinds are rejected explicitly.
- HTTP calls use a 12-second socket timeout and a 4 MiB response cap. `HTTPSConnection`
  does not follow redirects, so credentials cannot be forwarded to another origin.
- Stable safe error codes (never provider bodies): `tts_configuration_error`,
  `tts_authentication_failed`, `tts_timeout`, `tts_request_failed`,
  `tts_synthesis_failed`, `tts_invalid_audio`, `tts_empty_text`,
  `tts_text_too_long`, `tts_unsupported_language`, `tts_unsupported_message_kind`.
- **Text fallback:** on any failure the adapter raises `InferenceFailure`; it never
  returns partial or fabricated audio. The caller keeps the already-displayed text
  so the patient can still read the prompt. Final reviewed pre-recorded fallback
  clips are owned by R5/R3 (see handoff); this adapter guarantees the displayed-text
  fallback path, not the pre-recorded asset selection.

## Caching policy

- `_PromptCache` is a bounded, thread-safe LRU keyed by `(language, voice, prompt_id)`.
  Only `questionnaire` prompts that carry a stable `prompt_id` are cached, because
  those are static reviewed strings. A cache hit returns the stored bytes with
  `cached=True` and performs no network call.
- Confirmation and clarification messages are **patient-specific** and are never
  cached, even if a `prompt_id` is supplied. A questionnaire prompt without a
  `prompt_id` is also not cached. These behaviours are covered by unit tests and
  re-confirmed in the live smoke (`confirmation_not_cached: true`).

## CPU and GPU

The adapter is pure Python over HTTPS; it requires no Torch, FFmpeg, GPU or local
model. It is safe to run in R1's bounded threadpool or inference worker. Do not run
blocking synthesis directly on FastAPI's async event loop.

## Verification and actual smoke results

**95/95 local tests passed, including 20 new R2-06 tests.** New tests mock all Azure
HTTP and cover: language mapping (all seven codes, distinct voices, unknown rejected);
audio output with content-type metadata; all three message kinds; empty/whitespace
and overlong text rejected without a network call; unknown message kind; synthesis
failure propagating for the displayed-text fallback; questionnaire caching by
`prompt_id`; confirmation/clarification never cached; questionnaire-without-id not
cached; bounded cache eviction; missing/invalid configuration; token-then-synthesis
success; token auth failure; synthesis auth failure clearing the token; synthesis
timeout mapping; HTTP failure mapping; empty-audio rejection; connection-failure
mapping. Ruff lint and format checks pass.

From `backend`, offline verification:

```powershell
uv sync --locked
uv run python -m unittest discover -s tests -q
uv run ruff check app model_runtime benchmarks deploy/modal tests
uv run ruff format --check app/inference/tts.py tests/test_tts_adapter.py deploy/modal/tts_adapter_smoke.py
```

One temporary **CPU-only** Modal run (no GPU) used the real `azure-speech` secret and
fictional prompts for all seven languages. Every language synthesized successfully:

| Language | Voice | Audio bytes | Synthesis s | Cached on repeat |
| --- | --- | --- | --- | --- |
| English | `en-SG-LunaNeural` | 16,848 | 1.473 | yes |
| Mandarin | `zh-CN-XiaoxiaoNeural` | 15,840 | 0.665 | yes |
| Malay | `ms-MY-YasminNeural` | 21,888 | 0.702 | yes |
| Tamil | `ta-SG-VenbaNeural` | 12,960 | 0.716 | yes |
| Bengali | `bn-IN-TanishaaNeural` | 17,568 | 0.717 | yes |
| Tagalog | `fil-PH-BlessicaNeural` | 18,432 | 0.682 | yes |
| Indonesian | `id-ID-GadisNeural` | 19,584 | 0.686 | yes |

All outputs are valid MPEG audio (frame sync `0xFFF3`) with content-type
`audio/mpeg`; the questionnaire cache returned the second request without a network
call; confirmation text was not cached. App `ap-SPMzgSS1VeIEk1K6Jgs0lI` is
**stopped with 0 tasks**; `min_containers=0` and a 2-second scaledown mean no
persistent compute. Synthesis latencies are single smoke observations, not a
benchmark. Successful synthesis does **not** establish pronunciation quality,
translation accuracy or clinical-language suitability; manual listening review per
language remains pending. Portable evidence: `R2_06_EVIDENCE.json`.

Run locally (consumes a small amount of Azure/Modal credit; not required again for
this handoff):

```powershell
cd backend
uv sync --locked
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
uv run modal run deploy/modal/tts_adapter_smoke.py
```

## Integration requirements and ownership boundaries

- **R1** decides when to speak, prepares the exact server-approved native text,
  serializes synthesis off the async event loop, applies request limits, maps
  `InferenceFailure` codes to its responses and selects the audio delivery route.
  This adapter never confirms an answer, saves, advances the questionnaire or
  generates text. It only speaks text R1 supplies.
- **R5** owns reviewed seven-language questionnaire/confirmation/clarification
  wording and the stable `prompt_id` values used as cache keys, and owns any final
  reviewed pre-recorded fallback clips. Send only necessary bot text to Azure, never
  raw patient speech or history.
- **R3** plays the returned `audio/mpeg` as a Blob URL, disables recording during
  playback, and renders the displayed-text fallback when synthesis fails.
- No existing shared API contract or teammate implementation file was changed. The
  `azure-speech` secret and its `SPEECH_KEY`/`SPEECH_REGION` keys are reused as-is.

**R2-06 is ready for review; stop before R2-07.**

Official references:
[Azure Speech REST text to speech](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech),
[Azure Speech language and voice support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts),
[Modal Secrets](https://modal.com/docs/guide/secrets).
