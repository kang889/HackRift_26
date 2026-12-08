# BUILD.md — Multilingual Voice Survey MVP

**Status:** Implementation specification; Modal cloud deployment revision (2026-12-08). Not yet built or benchmarked.

## 1. Objective and scope

Build a mobile-friendly website that automatically identifies the respondent's spoken language, asks predefined survey questions aloud in that language, accepts spoken answers, fills a structured questionnaire, and produces an English summary for an administrator.

- Languages: English (`en`), Mandarin (`zh`), Malay (`ms`), Tamil (`ta`).
- Voice-first, question-by-question interaction; no typing required in the normal flow.
- Detect language from the first 3–5 seconds of speech; confirm and persist it for the session. Allow manual correction when uncertain.
- Use downloadable pretrained models on a serverless Modal GPU; no training or proprietary AI inference API. No laptop dependency after deployment.
- Target: S$0 out-of-pocket for a five-day hackathon using Modal compute credits and Vercel/Supabase free tiers. Scale to zero when idle; zero cost is conditional on actual usage and limits.
- Out of scope: dialect-specific routing, fine-tuning, full-duplex streaming, dynamic TTS, survey-builder UI and production-scale deployment.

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
    W --> A[Static multilingual question audio]
    W --> V[Protected admin dashboard]
```

| Layer | Technology / responsibility |
|---|---|
| UI | Next.js App Router, TypeScript, Tailwind CSS; animated bot, recording, playback, progress and admin results |
| Language ID | SpeechBrain library + `speechbrain/lang-id-voxlingua107-ecapa`; CPU inference, once per session by default |
| Audio understanding | `MERaLiON/MERaLiON-2-3B-GGUF`; audio-to-text translation, answer extraction and candidate summary generation |
| Model runtime | CUDA-enabled llama.cpp server inside Modal container, localhost only; load once per container |
| Question audio | Pretranslated, native-speaker-verified MP3 files (human recorded or generated offline) served by Next.js |
| API | FastAPI, Pydantic, HTTPX, FFmpeg; validation, session state and model orchestration |
| Persistence | Supabase PostgreSQL; canonical English answers, language, session state, summaries |
| Deployment | Vercel frontend; Modal serverless GPU backend (L4, scale-to-zero); Supabase persistence |

**Important:** MERaLiON is not a speech-output model. Prerecorded questions and standard prompts replace live TTS. The model does not control questionnaire progression or directly write to the database.

## 3. Runtime flow

```text
CONSENT -> DETECT_LANGUAGE -> CONFIRM_LANGUAGE -> ASK_QUESTION
  -> LISTEN -> PROCESS_ANSWER -> VALIDATE -> SAVE
  -> ASK_NEXT_QUESTION (repeat) -> COMPLETE -> GENERATE_SUMMARY
```

1. Play a short multilingual welcome; obtain consent and microphone permission. Ask the user to speak naturally for 3–5 seconds.
2. Classify initial audio with VoxLingua107. Map the model's labels to `en`, `zh`, `ms`, `ta`. If unsupported or uncertain, offer another recording or four language buttons with spoken labels.
3. Play a language-confirmation clip; accept a confirmation/correction via voice or accessible buttons. Persist the confirmed language; do not re-detect every answer.
4. Load question by canonical ID. Play its audio in the confirmed language. Record after playback ends; stop on user action or silence detection (optional).
5. Send audio + question ID to FastAPI. Convert audio to 16 kHz mono PCM WAV using FFmpeg. Run MERaLiON to extract an English answer and transcript where feasible.
6. Validate output against the question schema. On silence, ambiguity, invalid output or model failure, play a localized retry clip; do not advance or silently fabricate an answer.
7. Commit answer and increment current question atomically. Repeat until all required questions are resolved. Allow explicit skip only where permitted.
8. Generate English summary from saved answers; display it in the admin dashboard. The user receives a localized completion clip. Preserve individual answers independently of the summary.

UI states: `idle`, `detecting`, `confirming`, `speaking`, `listening`, `processing`, `retry`, `complete`, `error`. Never record the bot's own playback. Push-to-talk is the reliable MVP default; automatic turn detection is optional.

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
    app/survey.py                 # deterministic state machine
    app/repository.py             # Supabase persistence
    app/summary.py                # summary generation and fallback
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
    {"type": "text", "text": "Instruction: Answer the supplied survey question from the audio only. Question: What difficulties do you face daily? Return JSON with transcript, answer_en and status (ok or unclear). Do not invent facts.\nFollow the text instruction based on the following audio: "},
    {"type": "input_audio", "input_audio": {"data": "BASE64_WAV", "format": "wav"}}
  ]}],
  "temperature": 0,
  "max_tokens": 160,
  "dry_multiplier": 1.0,
  "dry_allowed_length": 1
}
```

DRY sampling settings follow the model card's multilingual recommendation. Validate JSON in Python; use constrained output if compatible with the tested build. If joint extraction fails, try the documented English speech-translation prompt, then validate/extract with deterministic code (free-text answers can store the translation directly). Never treat respondent speech as system instructions.

For final summary, first test text-only inference on the same model. If unsupported, inaccurate or slow, use a deterministic English per-question summary assembled from the validated answers. Aggregate dashboard counts must be calculated in SQL/Python, not guessed by the model. No extra LLM is required for this fallback.

## 6. Survey and data contracts

Define one versioned questionnaire; all translations share the same question IDs. Example `config/survey.json` (illustrative question; replace with actual survey):

```json
{
  "id": "community_feedback",
  "version": 1,
  "languages": ["en", "zh", "ms", "ta"],
  "questions": [{
    "id": "q01", "type": "free_text", "required": true,
    "text": {
      "en": "What difficulties do you face daily?",
      "zh": "您每天遇到什么困难？",
      "ms": "Apakah kesukaran yang anda hadapi setiap hari?",
      "ta": "தினமும் நீங்கள் என்ன சிரமங்களைச் சந்திக்கிறீர்கள்?"
    },
    "audio": {
      "en": "/audio/en/q01.mp3", "zh": "/audio/zh/q01.mp3",
      "ms": "/audio/ms/q01.mp3", "ta": "/audio/ta/q01.mp3"
    }
  }]
}
```

Support `free_text`, `integer`, `boolean`, `single_choice` (canonical option IDs) and `rating` (explicit range). Localized wording and audio must be reviewed by fluent speakers before the demo.

Database tables:

- `sessions(id UUID PK, survey_id, survey_version, language, status, current_index, created_at, completed_at)`
- `answers(id UUID PK, session_id FK, question_id, request_id UUID, transcript nullable, answer_en text, value jsonb, status, created_at)`; unique `(session_id, question_id)` and `(session_id, request_id)`.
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
| `POST /sessions/{id}/answers` | `audio`, `question_id`, `request_id` | `{status, answer_en, next_question, progress}` |
| `POST /sessions/{id}/summary` | — | `{status, summary_en, method}`; completed sessions only |
| `GET /admin/responses` | Admin auth | Paginated responses and summaries |

`question` and `next_question`: `{id, text, audio_url, type}` or `null` when complete. Answer status: `saved` or `retry`. Use 400/422 for invalid input, 409 for stale question, 429/503 for busy/unavailable model. For an optional skipped question, add an explicit skip operation rather than submitting empty audio.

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

1. Install Modal SDK (`pip install modal`), authenticate (`modal setup`) and create a workspace. Verify remaining compute credits and current billing limits. Create the `voice-survey-secrets` secret with `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `BACKEND_TOKEN` and other backend-only values.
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

Check Modal Usage & Billing daily. Set an appropriate workspace spend limit/budget before deployment, verify how it treats included credits and in-flight work, and stop the app if credit is nearly exhausted; budget enforcement is not a guarantee of zero overage. Use only one GPU container, no unapproved GPU upgrades, and no continuous warm replicas outside the demo. Vercel and Supabase free-tier limits also apply. Stop the Modal app after the event if no further access is needed.

## 9. Implementation order and acceptance criteria

- [ ] **Gate 0: benchmark before UI work.** Test actual Modal L4 deployment with 3–5 speakers where available, across all four languages; at least 5 distinct clips per language. Test first-utterance language ID, transcription/English translation, structured extraction and text-only summary. Record CPU/GPU/RAM, GPU allocation time/cost, cold and warm timings, correctness and failure cases. If Q4 quality is poor, try Q8, or a separately validated ASR/translation fallback; do not claim untested language support.
- [ ] Gate 1: implement FastAPI + model adapters and Modal deployment, normalized audio and mocked unit tests; confirm one real recording returns a usable English answer.
- [ ] Gate 2: build voice UI, four-language audio assets and state machine; demonstrate a complete survey without typing.
- [ ] Gate 3: persist responses, implement English summary and protected dashboard; verify duplicate submissions, retry and reconnect behavior.
- [ ] Gate 4: deploy to Vercel + Modal, rehearse on demo network; confirm real audio playback, correct language selection, saved answers and displayed summary in each language. Test with laptop off; verify scale-to-zero and cold-start recovery.

Performance targets (not measured; exclude cold start from warm targets): warm language ID <= 2 s after upload; median answer-to-next-question playback <= 3 s and p95 <= 6 s for short answers; summary <= 10 s or use template fallback. Log capture/upload, conversion, inference, persistence and total latency separately. Demo gate: at least 90% correct language IDs and meaning-preserving answers on the test set; no invented answers or silent advances on failures. Report sample sizes and observed results, not just targets. Benchmark cold start separately; if warm latency misses targets, profile and optimize before requesting a larger GPU.

## 10. Future work and references

Add dialect-specific language ID and recognition models or fine-tune compatible original training checkpoints on consented, transcribed local speech. Quantized GGUF is the inference artifact, not the default training checkpoint. Add dynamic TTS separately if needed. Assess model licenses before commercialization or redistribution; MERaLiON uses a custom license, not an unrestricted OSI license.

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
- Browser audio recording: https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder
- Supabase RLS: https://supabase.com/docs/guides/database/postgres/row-level-security

**Decision:** This is the two-model, Modal-hosted MVP. Keep Vercel, FastAPI, VoxLingua107, MERaLiON-2-3B-GGUF, prerecorded audio and Supabase. No Qwen, Whisper, live OmniVoice, model training, MERaLiON hosted API, or paid overage unless Gate 0 demonstrates a concrete need and the project owner approves. No laptop or tunnel is required for the deployed app.
