# BUILD.md — Multilingual Voice Survey MVP

**Status:** Implementation specification; Modal cloud deployment + mandatory bounded follow-ups and dynamic Azure TTS (2026-12-08). Documentation verified; application not yet built or benchmarked.

## 1. Objective and scope

Build a mobile-friendly **voice survey interviewer**. On entering the website, the respondent speaks naturally; the app identifies and confirms their language, speaks to them in that language, asks the original questionnaire questions aloud, listens to their spoken answers, records the answers in structured form, and produces a final English summary for an administrator. The respondent does not need to type. The questionnaire is the source of truth, not an unrestricted chatbot.

- Languages: English (`en`), Mandarin (`zh`), Malay (`ms`), Tamil (`ta`).
- Voice-first, question-by-question interaction; no typing required in the normal flow.
- Detect language from the first 3–5 seconds of speech; confirm and persist it for the session. Allow manual correction when uncertain.
- Use two downloadable pretrained models on a serverless Modal GPU; no training. Azure Speech is the hosted TTS API; no hosted ASR/LLM API. No laptop dependency after deployment.
- Target: S$0 out-of-pocket for a five-day hackathon using Modal compute credits and Vercel/Supabase/Azure Speech F0 free tiers. Scale to zero when idle; zero cost is conditional on actual usage and limits.
- **P0 (mandatory):** automatically detect and confirm language, speak original questionnaire questions using Azure neural TTS, understand spoken answers, ask one targeted follow-up if required information is vague, save English answers and generate a final English summary. Dynamic TTS is enabled by default; use reviewed localized audio as a resilience fallback.
- **Follow-up policy:** FastAPI tracks the current questionnaire item and relevant turns; MERaLiON proposes clarifications, with reviewed question-specific prompts as a fallback. A successful demo must support clarification even if generated follow-up text is disabled. See section 10. No unrestricted chatbot or free-form survey planning.
- Out of scope: dialect-specific routing, fine-tuning, full-duplex streaming, unrestricted chat, survey-builder UI and production-scale deployment. No claim of support for Hokkien/Cantonese in this MVP.

## 2. Architecture

```mermaid
flowchart TD
    U[Respondent: microphone and speaker] <--> W[Next.js frontend on Vercel]
    W <-->|Same-origin API| P[Next.js server-side proxy]
    P <-->|HTTPS; server-only authentication| F[FastAPI on Modal L4 GPU]
    F --> L[SpeechBrain VoxLingua107-ECAPA: language ID]
    F <-->|Container-local HTTP| M[CUDA llama.cpp: MERaLiON-2-3B-GGUF]
    R[(Modal Volume: model weights)] --> M
    R --> L
    F <-->|Server-side credentials| D[(Supabase PostgreSQL)]
    F --> T[Azure Speech neural TTS]
    W --> A[Localized fallback audio]
    W --> V[Protected admin dashboard]
```

| Layer | Technology / responsibility |
|---|---|
| UI | Next.js App Router, TypeScript, Tailwind CSS; animated bot, recording, playback, progress and admin results |
| Language ID | SpeechBrain library + `speechbrain/lang-id-voxlingua107-ecapa`; CPU inference, once per session by default |
| Audio understanding | `MERaLiON/MERaLiON-2-3B-GGUF`; audio-to-text translation, answer extraction and candidate summary generation |
| Model runtime | CUDA-enabled llama.cpp server inside Modal container, localhost only; load once per container |
| Voice output | Azure Speech neural TTS via REST; localized, reviewed questionnaire text and generated clarification text; static MP3 fallback served by Next.js |
| API | FastAPI, Pydantic, HTTPX, FFmpeg; validation, session state and model orchestration |
| Persistence | Supabase PostgreSQL; canonical English answers, language, session state, clarification turns, summaries |
| Deployment | Vercel frontend; Modal serverless GPU backend (L4, scale-to-zero); Supabase persistence |

**Important:** MERaLiON returns text, not speech. Azure TTS speaks the selected question or clarification. FastAPI owns question selection, answer validation, progression and persistence. Only two self-hosted models are needed; Azure synthesis does not consume an additional Modal GPU. Reviewed static clips remain a fallback, not the primary voice output.

## 3. Runtime flow

```text
CONSENT -> DETECT_LANGUAGE -> CONFIRM_LANGUAGE -> ASK_QUESTION (TTS)
  -> LISTEN -> PROCESS_ANSWER -> VALIDATE
  -> [vague: ASK_CLARIFICATION (TTS) -> LISTEN -> PROCESS_ANSWER -> VALIDATE]
  -> SAVE -> ASK_NEXT_QUESTION (repeat) -> COMPLETE -> GENERATE_SUMMARY
```

1. Play a short multilingual welcome; obtain consent and microphone permission. Ask the user to speak naturally for 3–5 seconds.
2. Classify initial audio with VoxLingua107. Map the model's labels to `en`, `zh`, `ms`, `ta`. If unsupported or uncertain, offer another recording or four language buttons with spoken labels.
3. Confirm language using a localized spoken prompt; accept voice or accessible buttons. Persist the confirmed language; do not re-detect every answer.
4. Load the first unanswered question by canonical ID. Synthesize its reviewed localized text using Azure TTS and play it. Start recording after playback ends; stop on user action or silence detection (optional).
5. Send audio + question ID + request ID to FastAPI. Convert to 16 kHz mono PCM WAV with FFmpeg. MERaLiON extracts the English answer, transcript where feasible, and candidate clarification decision. Supply the current question and relevant previous turn when clarifying.
6. Validate output against the question schema and completeness rule. On silence, unintelligible speech, malformed output or model failure, retry without advancing. If a meaningful answer is too vague to satisfy the question, ask one relevant clarification in the confirmed language (section 10). A legitimate short answer must not be treated as vague. Combine supported facts from the two turns; do not invent details.
7. Commit final answer and increment current question atomically. Play the next original question in the confirmed language. Repeat until all required items have a saved answer or explicit unresolved/declined status according to survey policy.
8. Automatically generate a final English summary from saved answers; display it in the admin dashboard. Speak a localized completion message. Preserve individual answers independently of the summary.

UI states: `idle`, `detecting`, `confirming`, `speaking`, `listening`, `processing`, `clarifying`, `retry`, `complete`, `error`. Never record the bot's own playback. Push-to-talk is the reliable MVP default; automatic turn detection is optional. Use the same audio player for TTS and fallback clips.

## 4. Repository structure

```text
voice-survey/
  BUILD.md
  frontend/
    app/page.tsx                  # respondent UI
    app/admin/page.tsx            # protected responses and summaries
    app/api/voice/[...path]/route.ts # allowlisted server-side proxy
    components/VoiceBot.tsx
    lib/audio.ts                  # MediaRecorder, playback, permissions
    lib/api.ts
    public/audio/{en,zh,ms,ta}/   # q01.mp3, retry.mp3, confirm.mp3, etc.
    .env.example
  backend/
    app/main.py                   # API routes, startup and health
    app/schemas.py                # Pydantic request/response models
    app/audio.py                  # WAV conversion and input checks
    app/language_id.py            # SpeechBrain wrapper
    app/meralion.py               # llama.cpp HTTP adapter
    app/survey.py                 # deterministic state machine + bounded clarification
    app/repository.py             # Supabase persistence
    app/summary.py                # summary generation and fallback
    app/tts.py                    # Azure REST adapter and fallback selection
    config/survey.json
    tests/
    requirements.txt
    modal_app.py                  # GPU image, volume, deployment, startup
    .env.example
  supabase/migrations/001_init.sql
  scripts/benchmark.py
  models/                         # optional local cache; ignored by Git
```

## 5. Model setup and integration

### Language identification

```python
from speechbrain.inference.classifiers import EncoderClassifier

lid = EncoderClassifier.from_hparams(
    source="speechbrain/lang-id-voxlingua107-ecapa",
    savedir="/models/voxlingua107",  # Modal Volume; override for local dev
    run_opts={"device": "cpu"},
)
_, log_score, _, labels = lid.classify_file(wav_path)
label = labels[0].split(":", 1)[0]
score = float(log_score.exp().item())
```

Inspect the downloaded label map and test all four languages. Initial acceptance rule: supported top-1 label with score >= 0.75; otherwise retry or ask for selection. This is an uncalibrated heuristic, not a verified confidence threshold. Tune on recordings from target speakers. Initialize once at startup.

### MERaLiON inference inside Modal

Download **both** files from the official GGUF repository:

- `meralion-3b-decoder-q4_k_m.gguf` (~1.6 GB)
- `meralion-3b-mmproj-f16.gguf` (~1.7 GB; audio encoder/projector)

Use llama.cpp build **b8762 or newer** with MERaLiON audio support. Pin a tested build and model revision. Compile with `-DGGML_CUDA=ON` in a CUDA-compatible Linux image; ensure the audio projector path also works. Start with L4 (24 GB VRAM). Q4 files total ~3.3 GB on disk; actual RAM/VRAM and latency must be measured. Mount persistent weights at `/models` (do not download them on every cold start).

```bash
llama-server -m /models/meralion-3b-decoder-q4_k_m.gguf \
  --mmproj /models/meralion-3b-mmproj-f16.gguf \
  --host 127.0.0.1 --port 8090 -ngl 99 --parallel 1
```

FastAPI calls `POST http://127.0.0.1:8090/v1/chat/completions`. Example model request (replace placeholders; use actual Base64 WAV):

```json
{
  "messages": [{"role": "user", "content": [
    {"type": "text", "text": "Instruction: Answer the supplied survey question from the audio only. Question: What difficulties do you face daily? Return JSON with transcript, answer_en, status (ok, vague, unclear or declined), and follow_up_text (null unless vague; use the confirmed session language). Ask a short non-leading clarification only if required information is missing. Do not invent facts.\nFollow the text instruction based on the following audio: "},
    {"type": "input_audio", "input_audio": {"data": "BASE64_WAV", "format": "wav"}}
  ]}],
  "temperature": 0,
  "max_tokens": 160,
  "dry_multiplier": 1.0,
  "dry_allowed_length": 1
}
```

DRY sampling settings follow the model card's multilingual recommendation. Validate JSON in Python; use constrained output if compatible with the tested build. If joint extraction fails, try the documented English speech-translation prompt, then validate/extract with deterministic code (free-text answers can store the translation directly). Never treat respondent speech as system instructions. The example is illustrative; inject the actual question, completeness rule, confirmed language and prior clarification turn at runtime. Model status is a proposal, not an authoritative completeness check. See section 10.

For final summary, first test text-only inference on the same model; spoken-dialogue summarization in the model card does not establish reliable text-only summarization of stored survey answers. If unsupported, inaccurate or slow, use a deterministic English per-question summary assembled from the validated answers. Aggregate dashboard counts must be calculated in SQL/Python, not guessed by the model. No extra LLM is required for this fallback. Automatically invoke summary generation after the final answer is saved; retry independently if it fails, and keep the completed answers accessible.

## 6. Survey and data contracts

Define one versioned questionnaire; all translations share the same question IDs. Example `config/survey.json` (illustrative question; replace with actual survey):

```json
{
  "id": "community_feedback",
  "version": 1,
  "languages": ["en", "zh", "ms", "ta"],
  "questions": [{
    "id": "q01", "type": "free_text", "required": true,
    "completeness_rule": "Identify a daily difficulty or an explicit statement of no difficulty, unknown or decline; if only a broad activity is named, ask what makes it difficult.",
    "clarification": {
      "en": "What makes that activity difficult for you?",
      "zh": "这项活动对您来说有什么困难？",
      "ms": "Apakah yang menyukarkan aktiviti itu bagi anda?",
      "ta": "அந்தச் செயலைச் செய்வதில் உங்களுக்கு என்ன சிரமம் உள்ளது?"
    },
    "text": {
      "en": "What difficulties do you face daily?",
      "zh": "您每天遇到什么困难？",
      "ms": "Apakah kesukaran yang anda hadapi setiap hari?",
      "ta": "தினமும் நீங்கள் என்ன சிரமங்களைச் சந்திக்கிறீர்கள்?"
    },
    "clarification_audio": {
      "en": "/audio/en/q01_clarify.mp3", "zh": "/audio/zh/q01_clarify.mp3",
      "ms": "/audio/ms/q01_clarify.mp3", "ta": "/audio/ta/q01_clarify.mp3"
    },
    "audio": {
      "en": "/audio/en/q01.mp3", "zh": "/audio/zh/q01.mp3",
      "ms": "/audio/ms/q01.mp3", "ta": "/audio/ta/q01.mp3"
    }
  }]
}
```

Support `free_text`, `integer`, `boolean`, `single_choice` (canonical option IDs) and `rating` (explicit range). Every question must define a completeness rule and reviewed localized clarification text/audio when clarification is applicable. Localized wording and audio (including the illustrative translations above) must be reviewed by fluent speakers before the demo.

Database tables:

- `sessions(id UUID PK, survey_id, survey_version, language, status, current_index, created_at, completed_at)`
- `answers(id UUID PK, session_id FK, question_id, request_id UUID, transcript nullable, answer_en text, value jsonb, status, created_at)`; unique `(session_id, question_id)` and `(session_id, request_id)`.
- `turns(id UUID PK, session_id FK, question_id, turn_index, request_id UUID, bot_text, answer_en nullable, status, created_at)`; unique `(session_id, request_id)` and `(session_id, question_id, turn_index)`. Persist pending clarification state and the exact selected reply; final answer may be assembled from multiple turns.
- `prompts(id UUID PK, session_id FK, language, text, fallback_audio_url, created_at)`; store server-approved spoken prompts and reuse on retries.
- `summaries(session_id PK/FK, summary_en text, method, created_at)`; method = `model` or `template`.

Do not store raw recordings by default; delete temporary files after processing. Store transcripts only with appropriate consent. Restrict session access with an opaque per-session token; restrict admin reads with Supabase Auth/RLS. Perform answer upsert + index advancement in one database transaction, using a Supabase RPC or equivalent. Duplicate submissions must be idempotent.

## 7. FastAPI endpoints

All state-changing calls require session authorization after creation. Use JSON except audio endpoints (`multipart/form-data`). Return actionable errors; never return a success status for an unsaved answer.

| Endpoint | Request | Response |
|---|---|---|
| `GET /health` | — | `{ready, lid_ready, model_ready}` |
| `POST /sessions` | `{survey_id, consent:true}` | `{session_id, session_token}` |
| `POST /sessions/{id}/detect-language` | `audio` | `{language, score, needs_confirmation}` |
| `POST /sessions/{id}/confirm-language` | `{language}` | `{language, question}` |
| `GET /sessions/{id}` | — | `{language, status, question, progress}` |
| `POST /sessions/{id}/answers` | `audio`, `question_id`, `request_id` | `{status, answer_en, next_question, reply, progress}` |
| `GET /sessions/{id}/prompts/{prompt_id}/audio` | Session authorization | Synthesized MP3; on failure frontend plays returned fallback URL |
| `POST /sessions/{id}/summary` | — | `{status, summary_en, method}`; completed sessions only |
| `GET /admin/responses` | Admin auth | Paginated responses and summaries |

`question` and `next_question`: `{id, text, type, reply}` or `null` when complete. `reply`: `{text, language, prompt_id, audio_url, fallback_audio_url}`; `audio_url` points to the authenticated same-origin proxy for the prompt audio endpoint. `reply` on an answer response is the actual next spoken prompt (next question, clarification, retry or completion). Answer status: `saved`, `retry`, `clarify`, or `unresolved`; `clarify` retains current question ID and progress. GET session returns pending reply for reconnect. Never accept arbitrary TTS text from the client. Fetch audio with session authorization, play as a Blob URL; on timeout/error use the fallback clip. Use 400/422 for invalid input, 409 for stale question, 429/503 for busy/unavailable model. For an optional skipped question, add an explicit skip operation rather than submitting empty audio.

Audio: browser `MediaRecorder` with supported WebM/Opus or MP4 format; detect MIME type, cap upload size (e.g. 3 MB) and recording duration (e.g. 20 s), convert with FFmpeg, reject invalid audio. Set bounded inference timeouts and one concurrent MERaLiON request for demo stability; show processing/warming state instead of freezing UI. Preserve request IDs across retries and never advance before persistence succeeds.

## 8. Modal deployment, security and budget

### 8.1 Deployment topology

Use one Modal GPU container for FastAPI + both models. VoxLingua107 runs on its CPU; MERaLiON runs through CUDA llama.cpp. No Cloudflare Tunnel or always-on laptop. Supabase is the durable source of session state; container memory and temporary files are disposable.

- Modal resources: `gpu="L4"`, `cpu=4.0`, `memory=16384` (MiB), `min_containers=0`, `max_containers=1`, `scaledown_window=60` seconds; single input at a time initially.
- Build a pinned CUDA-enabled image with Python, FFmpeg, CPU PyTorch/torchaudio, SpeechBrain, FastAPI, HTTPX, Supabase client and a CUDA-enabled llama.cpp binary. Include the backend source and survey config in the image.
- Use a named Modal Volume (`voice-survey-models`) at `/models`. A separate CPU-only setup function downloads both GGUF files and the VoxLingua107 assets at pinned revisions; commit the volume before starting the GPU app. Make subsequent initialization read-only with respect to model weights where feasible.
- Initialize the classifier and launch `llama-server` once per container using FastAPI lifespan (or Modal `@enter` with an equivalent class-based implementation). Poll its localhost health endpoint until ready; fail startup clearly if weights/CUDA are missing. Shut down the subprocess on lifespan exit. Do not expose port 8090 publicly.

Illustrative Modal entrypoint (`backend/modal_app.py`); image construction and FastAPI lifespan must be implemented and tested, not assumed complete:

```python
import modal

app = modal.App("voice-survey")
weights = modal.Volume.from_name("voice-survey-models", create_if_missing=True)
# image = ... pinned CUDA image with compiled llama-server and backend code

@app.function(
    image=image,
    gpu="L4", cpu=4.0, memory=16384,
    volumes={"/models": weights},
    secrets=[modal.Secret.from_name("voice-survey-secrets")],
    min_containers=0, max_containers=1, scaledown_window=60,
    timeout=300,
)
@modal.asgi_app(requires_proxy_auth=True)
def api():
    from app.main import app as fastapi_app
    return fastapi_app
```

### 8.2 Deployment procedure

1. Install Modal SDK (`pip install modal`), authenticate (`modal setup`) and create a workspace. Verify remaining compute credits and current billing limits. Create the `voice-survey-secrets` secret with `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `BACKEND_TOKEN`, `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` and other backend-only values. Create an Azure Speech F0 resource and verify all selected voices in its region before judging.
2. Implement and run CPU-only weight preparation (`modal run modal_app.py::prepare_models`); ensure all required files exist before serving. Test the CUDA image and models on the L4, measuring warm and cold requests separately.
3. From `backend/`, use `modal serve modal_app.py` for temporary development and `modal deploy modal_app.py` for a persistent endpoint. Copy the deployed HTTPS URL. Verify authenticated `/health` and real audio requests.
4. Create a Modal proxy token. Deploy `frontend/` to Vercel with server-only `BACKEND_URL` (Modal HTTPS URL), `MODAL_KEY`, `MODAL_SECRET`, and `BACKEND_TOKEN`. The Next.js proxy forwards `Modal-Key`, `Modal-Secret` and the application backend token. Never expose those values or Supabase service-role credentials to browser JavaScript. Allowlist routes and methods; enforce session ownership, admin authentication and rate limits. Protect even session creation with abuse controls.
5. Apply Supabase migrations and RLS. Set `MERALION_URL=http://127.0.0.1:8090` and `MODEL_DIR=/models` in the backend environment. Keep secrets, weights and recordings out of Git.
6. Keep uploaded audio below 3 MB to leave room for multipart overhead in the Vercel proxy; verify actual Vercel function body and duration limits. Configure request deadlines to accommodate measured startup/processing; surface warmup and retry states on timeout. If synchronous cold starts exceed the web request budget, warm via a protected request before judging (or implement a durable asynchronous job/polling flow only if needed).
7. Before judging, issue an authenticated warmup/real test request and optionally temporarily set `min_containers=1` during the demo window. Restore `min_containers=0` after judging. Avoid continual health polling/keepalive outside that window, since requests can keep the GPU warm. Verify the deployment from another phone while the development laptop is off.

### 8.3 Five-day cost controls (USD)

Modal Starter includes $30/month of eligible compute, not $30/day. Pricing checked 2026-12-08: L4 $0.000206/s, CPU $0.0000131/core/s, RAM $0.00000222/GiB/s. Planning estimate for one L4 + 4 physical CPU cores + 16 GiB RAM: approximately **$1.06 per billable container-hour**. Actual metering, build tasks, storage/egress beyond allowances and previous usage affect the total.

| Billable GPU container-hours/day | Five-day compute estimate |
|---:|---:|
| 2 | $10.58 |
| 4 | $21.16 |
| 5 | $26.45 |
| 6 | $31.74 |
| 24 | $126.97 |

$30 covers approximately 28.3 total hours at the assumed rate if all credits remain; target **20–25 hours total** to reserve credit for testing and CPU setup. The website and deployed endpoint can remain online for five calendar days without holding a GPU continuously. GPU startup, model loading, request processing, and the warm idle period all count towards billable runtime. Cold starts are expected after scale-to-zero; the first request may be much slower than warm requests.

Check Modal Usage & Billing daily. Set an appropriate workspace spend limit/budget before deployment, verify how it treats included credits and in-flight work, and stop the app if credit is nearly exhausted; budget enforcement is not a guarantee of zero overage. Use only one GPU container, no unapproved GPU upgrades, and no continuous warm replicas outside the demo. Vercel, Supabase and Azure Speech F0 limits also apply. Azure synthesis has no separate GPU allocation but a request handled in the Modal GPU container adds billable wall-clock time. Track TTS character usage, cap replies and requests per session, and cache repeated standard prompts; never automatically upgrade Azure to a paid tier. Stop the Modal app after the event if no further access is needed.

## 9. Implementation order and acceptance criteria

- [ ] **Gate 0: benchmark before UI work.** Test actual Modal L4 deployment with 3–5 speakers where available, across all four languages; at least 5 distinct clips per language. Test first-utterance language ID, transcription/English translation, structured extraction, clarification decisions, localized follow-up text, Azure TTS playback and text-only summary. Record CPU/GPU/RAM, GPU allocation time/cost, cold and warm timings, correctness and failure cases. If Q4 quality is poor, try Q8, or a separately validated ASR/translation fallback; do not claim untested language support.
- [ ] Gate 1: implement FastAPI + model adapters and Modal deployment, normalized audio and mocked unit tests; confirm one real recording returns a usable English answer.
- [ ] Gate 2: build voice UI, four-language reviewed prompts, Azure TTS adapter, fallback audio assets and state machine including one bounded clarification; demonstrate a complete survey without typing.
- [ ] Gate 3: persist responses, implement English summary and protected dashboard; verify duplicate submissions, pending clarification persistence, answer merging, retry and reconnect behavior.
- [ ] Gate 4: deploy to Vercel + Modal, rehearse on demo network; confirm real audio playback, correct language selection, saved answers, spoken clarifications, TTS fallback and displayed summary in each language. Test with laptop off; verify scale-to-zero and cold-start recovery.

Performance targets (not measured; exclude cold start from warm targets): warm language ID <= 2 s after upload; median answer-to-next-question playback <= 3 s and p95 <= 6 s for short answers; summary <= 10 s or use template fallback. Log capture/upload, conversion, inference, persistence and total latency separately. Demo gate: at least 90% correct language IDs and meaning-preserving answers on the test set; no invented answers or silent advances on failures. Report sample sizes and observed results, not just targets. Benchmark cold start separately; if warm latency misses targets, profile and optimize before requesting a larger GPU.

## 10. Mandatory bounded follow-ups and dynamic voice output

**Evidence and limitations:** The official [MERaLiON GGUF model card](https://huggingface.co/MERaLiON/MERaLiON-2-3B-GGUF) documents speech translation, spoken question answering and conversational prompting. This supports using the existing model to propose follow-up questions. It does not establish reliable multi-turn survey planning, calibrated vagueness detection, JSON extraction, multilingual follow-up accuracy or L4 latency. Azure's [voice list](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=text-to-speech) and [REST API](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech) document dynamic synthesis for the four target languages. MERaLiON itself does not synthesize audio. No additional self-hosted model is required. The following is an implementation plan, not benchmark results.

### 10.1 Clarification policy (enabled by default)

- `ENABLE_GENERATED_FOLLOWUPS=true` by default after validation; this flag only controls generated wording, not the mandatory clarification flow. Use reviewed question-specific prompts if disabled or if the model output fails validation.
- FastAPI selects the current original question, passes its completeness rule and relevant previous turn to MERaLiON, and parses the candidate `answer_en`, `status` and `follow_up_text`. Validate typed answers deterministically; for free-text, apply question-specific rules and treat model judgments as fallible. Do not ask for more detail solely because an answer is short.
- On vague answer, persist the pending turn and chosen follow-up idempotently, return `status=clarify` with unchanged progress. Do not advance. Prefer a short, neutral follow-up in the confirmed language when it is relevant and verified by the implemented checks; otherwise use reviewed localized clarification text. If language or relevance cannot be assessed reliably, default to reviewed wording.
- Next recording goes to the same question ID with a fresh request ID. Merge only supported facts from both turns. Contradictions require explicit correction or an unresolved marker, never a guess. Final answer + progression commit atomically. Reconnect restores pending clarification from Supabase, not container memory.
- Maximum one semantic clarification per question (ordinary recording retries are separate and also capped). If still vague, store actual partial answer with `insufficient_detail` or explicit unresolved/declined status according to survey policy. Never force disclosure or invent facts. Model cannot change survey order, call tools or write directly to the database.

Example (English rendering): “What difficulties do you face daily?” → “Getting around.” → “What makes getting around difficult for you?” → “My knees hurt when I walk.” → save both supported facts in English, then speak the next original questionnaire item. Clear first answers skip the follow-up.

### 10.2 Azure Speech neural TTS (primary voice output)

Use Azure Speech F0 for standard questions, clarifications, acknowledgement/retry and completion after language confirmation. Keep reviewed localized clips for startup and resilience. Azure is a proprietary hosted API, not a downloadable model. Published F0 allowance: 500,000 neural TTS characters/month, subject to subscription/region/quota. Verify current allowance before deployment. No paid upgrade without owner approval. MERaLiON Hokkien TTS is not the selected four-language voice engine; retain it as a future dialect option.

| Session language | Azure locale | Documented candidate voice |
|---|---|---|
| `en` | `en-SG` | `en-SG-LunaNeural` |
| `zh` | `zh-CN` | `zh-CN-XiaoxiaoNeural` |
| `ms` | `ms-MY` | `ms-MY-YasminNeural` |
| `ta` | `ta-SG` | `ta-SG-VenbaNeural` |


Implement `app/tts.py` using HTTPX and the official REST API. Keep credentials in Modal secrets. Resolve voice and locale exclusively from the confirmed session language. Build SSML with escaped text, obtain the documented short-lived token, and POST to `https://{region}.tts.speech.microsoft.com/cognitiveservices/v1` with `Authorization: Bearer ...`, `Content-Type: application/ssml+xml`, `X-Microsoft-OutputFormat: audio-16khz-32kbitrate-mono-mp3`. Return `audio/mpeg` from the authenticated prompt endpoint. Cache standard question/prompt audio keyed by language, voice and text hash; do not share personalized replies across sessions. Use bounded timeouts and character/rate limits; on failure play the matching reviewed static question/clarification clip. For a generated clarification, ensure its reviewed fallback belongs to the same original question. Record only after playback completes. Send necessary bot text only to Azure (no respondent audio or full history); avoid echoing sensitive personal details into synthesized replies.

**Mandatory acceptance gate:** demonstrate all four languages with clear, vague, contradictory, declined and off-topic answers. Confirm the bot asks a relevant non-leading follow-up for vague answers, retains question ID, merges without fabricating, speaks the correct language and resumes the questionnaire. Test generated text, reviewed clarification fallback, Azure timeout/quota errors and reconnect. Measure end-to-end latency including TTS. If generated follow-ups fail, use reviewed question-specific clarification prompts; do not remove the clarification feature. If Azure fails, play matching fallback audio; disclose fallback usage. Do not claim unrestricted conversation or untested accuracy.

## 11. Future work and references

Add dialect-specific language ID and recognition models or fine-tune compatible original training checkpoints on consented, transcribed local speech. Quantized GGUF is the inference artifact, not the default training checkpoint. Expand beyond bounded single-clarification interviewing only after the mandatory acceptance gate succeeds. Assess model licenses before commercialization or redistribution; MERaLiON uses a custom license, not an unrestricted OSI license.

Official implementation references:

- MERaLiON GGUF, filenames, build compatibility and audio API: https://huggingface.co/MERaLiON/MERaLiON-2-3B-GGUF
- Original MERaLiON checkpoint, capabilities and license: https://huggingface.co/MERaLiON/MERaLiON-2-3B
- VoxLingua107 model and inference: https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa
- SpeechBrain toolkit: https://github.com/speechbrain/speechbrain
- llama.cpp server: https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- Modal pricing: https://modal.com/pricing
- Modal ASGI deployment: https://modal.com/docs/guide/webhooks
- Modal autoscaling: https://modal.com/docs/guide/scale
- Modal Volumes: https://modal.com/docs/guide/volumes
- Modal proxy authentication: https://modal.com/docs/guide/webhook-proxy-auth
- Azure TTS voice list: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=text-to-speech
- Azure TTS REST integration: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech
- Azure Speech pricing and quotas: https://azure.microsoft.com/en-us/pricing/details/speech/ and https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-services-quotas-and-limits
- Browser audio recording: https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder
- Supabase RLS: https://supabase.com/docs/guides/database/postgres/row-level-security

**Decision:** Deliver the four-language voice interviewer with mandatory bounded clarification, Azure TTS as primary voice output and reviewed static fallback audio, two pretrained models, Vercel, Modal L4, FastAPI and Supabase. No laptop or tunnel is required. No Qwen, Whisper, live OmniVoice, training, MERaLiON hosted API, paid overage or additional self-hosted model without owner approval. Model capabilities are documented; actual multilingual follow-up quality, extraction accuracy, latency and costs remain unverified until the acceptance gates pass.
