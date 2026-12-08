# R2-04 — Audio preprocessing and language identification

**Implementation ready for review, 8 December 2026.** R2-04 only; no R2-05–09,
production deployment, model download or new dependency. BUILD and the supplied
TEAM_PLAN now describe the final patient-confirmed architecture with Qwen4B Q8.
R2-03 is closed as experiment completed / autonomous quality gate failed.

## Implemented

- [`app/audio.py`](../../app/audio.py): bounded WebM/Opus, MP4/AAC,
  Ogg/Opus/Vorbis and PCM WAV preprocessing using the existing FFmpeg runtime.
  Actual header/container/codec is checked; MIME cannot override it. Missing or
  octet-stream MIME uses verified content detection. Converts to 16,000 Hz mono
  signed 16-bit little-endian PCM WAV without changing the interpreted content.
- Input ≤3,000,000 bytes; decoded duration 0.25–20 s; probe/decode deadlines 5/10 s.
  A decode cap slightly beyond 20 s prevents excessive output; overlong decoded
  audio is **rejected**, never silently truncated and accepted. Exactly one audio
  stream, no video. Empty, unsupported, mismatched, malformed, corrupt, short,
  overlong and silent/very quiet audio return stable error codes.
- Fixed temporary paths, argv-only subprocesses, forced demuxer and local-only
  FFmpeg protocols; temporary audio directories are removed on success/error.
  Energy checks use RMS −50 dBFS and ≥0.1 s of active 20 ms frames at −45 dBFS by
  default. Thresholds are configurable heuristics; quiet speech may be rejected
  and loud noise may pass. This is not a robust speech detector.
- [`app/language_id.py`](../../app/language_id.py): a once-per-worker CPU
  SpeechBrain classifier built from the **existing verified local cache**.
  Full SpeechBrain checksums/revision are checked at initialization; local paths,
  pretrained-path override and offline mode prevent model downloads. It reuses
  R2-02's successful CPU loading strategy and existing locks/pins.
- Inference uses up to the first five seconds, requires ≥1 s of audio and checks
  that window for silence. All seven target codes map explicitly. Top-label score
  is uncalibrated; unsupported labels and scores <0.75 request manual selection.
  **Every suggestion requires patient confirmation**, including high scores.
- `SessionLanguageService`: detection never persists or advances. Explicit
  confirmation or manual selection writes through R1's injected session port.
  Stale revisions and implicit changes to already confirmed language fail.
  Manual selection works without recording/model availability. No production
  in-memory session store, public route, database migration or UI was added.

## Local use and tests

From `backend`, using the existing environment:

```powershell
uv sync --locked
uv run python -m unittest discover -s tests -q
uv run ruff check app model_runtime benchmarks deploy/modal tests
uv run ruff format --check app/audio.py app/language_id.py tests/test_audio_language.py deploy/modal/audio_language_smoke.py
```

**50/50 local tests passed**, including **18 new R2-04 tests**. New tests cover
audio failure/cleanup paths, misleading duration metadata, unsupported codecs
and video, silence, model score/label handling, all seven mappings, bounded LID
window, absent cache without downloading, confirmation-only persistence, manual
selection, state recovery through the port and stale/concurrent updates. Decoder,
classifier and teammate session dependencies are mocked in local tests. Tests
need no Torch, SpeechBrain, FFmpeg download or cloud. Local runtime inference
would require installed FFmpeg/ffprobe and the existing compatible model image;
these are not installed into the Python 3.13 web development environment here.

Initialize once in the eventual inference worker, not per request:

```python
from app.audio import AudioPreprocessor
from app.language_id import (
    LanguageIdentifier, SessionLanguageService, SpeechBrainCPUClassifier,
)

classifier = SpeechBrainCPUClassifier.from_cache('/models')
identifier = LanguageIdentifier(classifier)
service = SessionLanguageService(AudioPreprocessor(), identifier, sessions=repository)
# repository is R1/R5's authorised durable SessionLanguageStore implementation.
suggestion = service.detect_language(session_id, upload_bytes, content_type)
# Only after the patient's explicit action:
confirmed = service.confirm_language(
    session_id, selected_language,
    expected_language_revision=suggestion['language_revision'], source='manual',
)
```

The synchronous decoder/model work belongs in R1's bounded threadpool or
inference worker, not directly on FastAPI's async event loop. Apply upload limits
at proxy/route streaming boundaries before loading bytes. R2's size check is a
second boundary. Do not log recordings, transcripts or model inputs.

## Real CPU integration evidence

One short CPU-only check reused the cached runtime image, SpeechBrain weights
and existing fictional TTS WAVs. **No GPU, model downloads, new synthesis or
Translator request.** [Portable evidence](R2_04_EVIDENCE.json) records actual
results and both stopped test apps. This is not another model-selection benchmark.

Actual FFmpeg input conversion: stereo 48 kHz WebM/Opus, MP4/AAC,
Ogg/Vorbis and 24-bit PCM WAV → mono 16 kHz 16-bit PCM WAV. All four passed;
conversion/probe times **0.238–0.248 s**. Empty, oversized, silent, corrupt and
MIME-mismatched samples were rejected; temporary audio cleanup passed.
Runtime FFmpeg: **4.4.2-0ubuntu0.22.04.1**, from the existing image.

Cached SpeechBrain loaded in **5.241 s**, parameters exclusively on CPU.
Selected synthetic symptom clips:

| Expected | Detected | Score | Inference, s | Patient confirmation |
| --- | --- | --- | --- | --- |
| English | English | 0.9603 | 0.189 | Required |
| Mandarin | Chinese | 1.0000 | 0.128 | Required |
| Malay | Malay | 0.9999 | 0.144 | Required |
| Tamil | Tamil | 1.0000 | 0.145 | Required |
| Bengali | Bengali | 0.9998 | 0.145 | Required |
| Tagalog | Tagalog | 1.0000 | 0.136 | Required |
| Indonesian | Indonesian | 0.9030 | 0.139 | Required |

Seven selected fixtures were correctly identified. **This small reused synthetic
set does not establish real-speaker accuracy or reliable seven-language support.**
Earlier C results still include an Indonesian→Javanese error. No re-interpretation
of failed benchmark quality gates is justified by this smoke check.

Successful app `ap-beV3tJ2v4Cf4I0gs1YFPOt`: 17:59:55–18:00:32 SGT, stopped,
zero tasks. First CPU attempt was stopped after an omitted source-module mount
caused import failure; the mount was corrected before rerun. Both app lifetimes
are included in the conservative configured CPU/memory compute estimate:
**US$0.005775**, or **US$0.02 with allowance**, not an invoice. No GPU was
allocated despite reusing a CUDA-capable base image; no GPU model was loaded.

The one-shot check entrypoint is `deploy/modal/audio_language_smoke.py`.
Its fixture hashes must match existing `.cache/r2-03c` audio. It does not
generate/download replacements. It has already run successfully; no further
cloud run is required for this checkpoint.

## Required additive interfaces and handoff

R1/R5 session dependency is **mocked**, not implemented or deployed:

```python
get_language_state(session_id) -> SessionLanguageState
compare_and_set_language(session_id, expected_revision, language, source)
    -> SessionLanguageState  # atomically persists and increments revision
```

R1 must authorize session/consent before invoking the service. R5's adapter
persists `sessions.language`, revision, source and confirmation timestamp and
raises `LanguageConflict` on a competing update. R1 returns the current question,
controls whether language can change after interviewing starts, and invalidates
old-language prompts/pending interpretations when changing language. Service
recreation tests prove port usage, **not real Supabase durability**.

Existing endpoint paths/keys remain. R1-01/R3 integration additions from BUILD:

- Detection: existing `{language,score,needs_confirmation}` plus `supported`,
  `needs_manual_selection`, `detected_label`, `language_revision`.
- Confirm-language: retain `{language}`; add `source` and
  `expected_language_revision`. Legacy omission works only for the first
  unconfirmed revision 0; subsequent changes require an explicit current revision.
- Session/confirmation response adds `language_revision`. R1 maps exceptions:
  audio size 413; container/MIME/codec 415; bad duration/silence/corrupt input or
  unsupported selected language 422; stale language 409; decoder/model unavailable
  503. No failure advances the questionnaire.
- Future answer confirmation/correction endpoints, pending IDs/revisions,
  `pending_confirmation`/`rejected` status extensions and provenance are
  **documented only** in BUILD section 7. R1/R3 must coordinate those enum changes;
  an unchanged legacy client must not treat a draft as saved. R2-04 implements
  language confirmation only, not interpreted-answer confirmation or the survey.

R3 still needs actual MediaRecorder negotiation and phone/browser recording QA.
FFmpeg-generated containers exercise codecs, not Safari/Chrome device behavior.
R5 still needs reviewed seven-language questions/labels/templates and consented
real-speaker fixtures. R1/R5 must wire authorized durable sessions. Subsequent
Whisper/Translator/Qwen/TTS/confirmation/summary integration remains R2-05 onward
and the cross-role checkpoints. **Stop after R2-04 for owner review.**

Official references: [FFmpeg](https://ffmpeg.org/ffmpeg.html),
[MediaRecorder format negotiation](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder/isTypeSupported_static),
[pinned SpeechBrain classifier interface](https://speechbrain.readthedocs.io/en/v1.0.3/API/speechbrain.inference.classifiers.html).
