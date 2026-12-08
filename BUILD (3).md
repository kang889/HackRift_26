# BUILD.md — Multilingual Voice Survey MVP

**Status:** Implementation specification; not yet built or benchmarked.

## 1. Objective and scope

Build a mobile-friendly website that automatically identifies the respondent's spoken language, asks predefined survey questions aloud in that language, accepts spoken answers, fills a structured questionnaire, and produces an English summary for an administrator.

- Languages: English (`en`), Mandarin (`zh`), Malay (`ms`), Tamil (`ta`).
- Voice-first, question-by-question interaction; no typing required in the normal flow.
- Detect language from the first 3–5 seconds of speech; confirm and persist it for the session. Allow manual correction when uncertain.
- Use downloadable pretrained models; no training, proprietary AI API or rented GPU required for the proposed local demo.
- Target: S$0 additional hosting/compute cost, subject to hardware, free-tier limits and licensing.
- Out of scope: dialect-specific routing, fine-tuning, full-duplex streaming, dynamic TTS, survey-builder UI and production-scale deployment.

## 2. Architecture

```mermaid
flowchart TD
    U[Respondent: microphone and speaker] <--> W[Next.js frontend on Vercel]
    W <-->|Same-origin API| P[Next.js server-side proxy]
    P <-->|HTTPS via Cloudflare Tunnel| F[FastAPI on demo laptop]
    F --> L[SpeechBrain VoxLingua107-ECAPA: language ID]
    F <-->|Local HTTP| M[llama.cpp: MERaLiON-2-3B-GGUF]
    F <-->|Server-side credentials| D[(Supabase PostgreSQL)]
    W --> A[Static multilingual question audio]
    W --> V[Protected admin dashboard]
```

| Layer | Technology / responsibility |
|---|---|
| UI | Next.js App Router, TypeScript, Tailwind CSS; animated bot, recording, playback, progress and admin results |
| Language ID | SpeechBrain library + `speechbrain/lang-id-voxlingua107-ecapa`; CPU inference, once per session by default |
| Audio understanding | `MERaLiON/MERaLiON-2-3B-GGUF`; audio-to-text translation, answer extraction and candidate summary generation |
| Model runtime | llama.cpp server, localhost only; keep model loaded |
| Question audio | Pretranslated, native-speaker-verified MP3 files (human recorded or generated offline) served by Next.js |
| API | FastAPI, Pydantic, HTTPX, FFmpeg; validation, session state and model orchestration |
| Persistence | Supabase PostgreSQL; canonical English answers, language, session state, summaries |
| Deployment | Vercel frontend; local backend exposed over Cloudflare Quick Tunnel during the demo |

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
    .env.example
  supabase/migrations/001_init.sql
  scripts/benchmark.py
  models/                         # ignored by Git; local weights only
```

## 5. Model setup and integration

### Language identification

```python
from speechbrain.inference.classifiers import EncoderClassifier

lid = EncoderClassifier.from_hparams(
    source="speechbrain/lang-id-voxlingua107-ecapa",
    savedir="models/voxlingua107",
    run_opts={"device": "cpu"},
)
_, log_score, _, labels = lid.classify_file(wav_path)
label = labels[0].split(":", 1)[0]
score = float(log_score.exp().item())
```

Inspect the downloaded label map and test all four languages. Initial acceptance rule: supported top-1 label with score >= 0.75; otherwise retry or ask for selection. This is an uncalibrated heuristic, not a verified confidence threshold. Tune on recordings from target speakers. Initialize once at startup.

### MERaLiON local inference

Download **both** files from the official GGUF repository:

- `meralion-3b-decoder-q4_k_m.gguf` (~1.6 GB)
- `meralion-3b-mmproj-f16.gguf` (~1.7 GB; audio encoder/projector)

Use llama.cpp build **b8762 or newer** with MERaLiON audio support. Pin a tested build and model revision. CPU baseline; enable GPU offloading only if available. Q4 files total ~3.3 GB on disk; runtime RAM is higher and must be measured.

```bash
llama-server -m models/meralion-3b-decoder-q4_k_m.gguf \
  --mmproj models/meralion-3b-mmproj-f16.gguf \
  --host 127.0.0.1 --port 8090 -ngl 0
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

Audio: browser `MediaRecorder` with supported WebM/Opus or MP4 format; detect MIME type, cap upload size (e.g. 3 MB) and recording duration (e.g. 20 s), convert with FFmpeg, reject invalid audio. Set inference timeout and one concurrent MERaLiON request for demo stability; show processing state instead of freezing UI.

## 8. Deployment and security

1. Install Python (compatible with pinned PyTorch/SpeechBrain), FFmpeg, Node.js and llama.cpp. Create virtual environment; install FastAPI, Uvicorn, SpeechBrain, CPU PyTorch/torchaudio, python-multipart, HTTPX, Supabase and test dependencies. Pin versions after smoke test.
2. Download weights, start llama.cpp, start FastAPI: `uvicorn app.main:app --host 127.0.0.1 --port 8000` from `backend/`.
3. Run frontend locally (`npm install && npm run dev`); verify the complete local flow before deploying.
4. Start tunnel: `cloudflared tunnel --url http://127.0.0.1:8000`. Keep laptop awake and connected. Quick Tunnel URL changes on restart and has no uptime guarantee.
5. Deploy `frontend/` to Vercel. Set server-only `BACKEND_URL` to tunnel HTTPS URL and `BACKEND_TOKEN` to a strong random shared secret. Next.js proxy attaches it; FastAPI rejects unauthorized calls. Allowlist proxy methods/routes; enforce session ownership, rate limits and admin authentication. Never expose llama.cpp directly or put secrets in `NEXT_PUBLIC_*` variables.
6. Apply Supabase migration; keep service-role key backend-only. Environment: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `BACKEND_TOKEN`, `MERALION_URL`, `MODEL_DIR`. Keep `.env`, weights and recordings out of Git.
7. Warm both models before judging. If tunnel/Wi-Fi fails, run the same application locally on the demo laptop. Vercel and Supabase require network access; a fully offline fallback would need local persistence (not MVP).

## 9. Implementation order and acceptance criteria

- [ ] **Gate 0: benchmark before UI work.** Test actual hardware with 3–5 speakers where available, across all four languages; at least 5 distinct clips per language. Test first-utterance language ID, transcription/English translation, structured extraction and text-only summary. Record CPU/GPU/RAM, cold and warm timings, correctness and failure cases. If Q4 quality is poor, try Q8, or a separately validated ASR/translation fallback; do not claim untested language support.
- [ ] Gate 1: implement local FastAPI + model adapters, normalized audio and mocked unit tests; confirm one real recording returns a usable English answer.
- [ ] Gate 2: build voice UI, four-language audio assets and state machine; demonstrate a complete survey without typing.
- [ ] Gate 3: persist responses, implement English summary and protected dashboard; verify duplicate submissions, retry and reconnect behavior.
- [ ] Gate 4: deploy to Vercel + tunnel, rehearse on demo network; confirm real audio playback, correct language selection, saved answers and displayed summary in each language.

Performance targets (not measured): warm language ID <= 2 s after upload; median answer-to-next-question playback <= 3 s and p95 <= 6 s for short answers; summary <= 10 s or use template fallback. Log capture/upload, conversion, inference, persistence and total latency separately. Demo gate: at least 90% correct language IDs and meaning-preserving answers on the test set; no invented answers or silent advances on failures. Report sample sizes and observed results, not just targets.

## 10. Future work and references

Add dialect-specific language ID and recognition models or fine-tune compatible original training checkpoints on consented, transcribed local speech. Quantized GGUF is the inference artifact, not the default training checkpoint. Add dynamic TTS separately if needed. Assess model licenses before commercialization or redistribution; MERaLiON uses a custom license, not an unrestricted OSI license.

Official implementation references:

- MERaLiON GGUF, filenames, build compatibility and audio API: https://huggingface.co/MERaLiON/MERaLiON-2-3B-GGUF
- Original MERaLiON checkpoint, capabilities and license: https://huggingface.co/MERaLiON/MERaLiON-2-3B
- VoxLingua107 model and inference: https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa
- SpeechBrain toolkit: https://github.com/speechbrain/speechbrain
- llama.cpp server: https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- Cloudflare Quick Tunnels: https://developers.cloudflare.com/tunnel/setup/
- Browser audio recording: https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder
- Supabase RLS: https://supabase.com/docs/guides/database/postgres/row-level-security

**Decision:** This is the two-model, local-inference MVP. Do not add Qwen, Whisper, live OmniVoice, model training or paid infrastructure unless Gate 0 demonstrates a concrete need and the project owner approves the change.
