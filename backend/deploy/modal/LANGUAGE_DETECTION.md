# Adaptive short-phrase language detection

The local patient app now tries a short phrase instead of requiring a fixed
3–5-second recording. Language selection always requires an explicit patient tap.
No medical answer is interpreted or confirmed during this step.

## Capture and decision

- The language screen uses a local AudioWorklet to capture mono PCM. Browser echo
  cancellation and noise suppression are requested. Other answer recording is
  unchanged. There are no new dependencies, model weights or paid APIs.
- An energy gate excludes leading silence from the sample budget. Try after about
  1.2 seconds of active sound; if uncertain, try cumulative 2.4 and 4.2 seconds.
  There is at most one request in flight and three requests per hold. Capture stops
  after eight seconds, on release, on a confident suggestion, or on cancellation.
- Each probe is a standalone mono 16 kHz PCM WAV. Release during a request reuses
  that result unless substantially more speech was captured. Stop, manual language
  choice, tab hiding and unmount discard capture and ignore late responses.
- Server selection chooses the most active contiguous window of up to five
  seconds, trims its edges with 100 ms padding and preserves internal pauses.
  At least one second of selected audio is required. This is an **energy heuristic**,
  not a trained speech/noise detector: background noise can pass it.
- SpeechBrain evaluates all 107 labels, including unsupported languages. Scores
  are not renormalized to the seven supported languages. The existing top-score
  threshold remains **0.75**; an additional configurable top-two margin check has
  default **0.15**. These are uncalibrated model scores, not accuracy percentages.
  For normalized scores, the 0.75 threshold already implies a large lead, so the
  default margin check adds diagnostics rather than demonstrated accuracy gains.
- An uncertain supported label remains available as a clearly marked **possible**
  language with a one-tap manual confirmation. Unsupported guesses offer retry or
  manual selection. Nothing automatically changes the confirmed session language.

The worklet requires a modern browser and a secure context (localhost is allowed).
If capture is unsupported or denied, manual language selection remains available.
Microphone/browser integration has not been manually verified in this session.

## Diagnostic metadata

Existing routes are preserved. Optional response fields expose `runner_up_score`,
`score_margin`, `speech_seconds`, `selection_ms`, `classifier_ms`, `model_load_ms`
and `preprocess_ms`; older clients may ignore these. `model_load_ms` measures
identifier acquisition, including initial cache verification and model loading;
subsequent calls are near zero. The frontend Debug panel shows these fields plus
end-to-end request latency. Container startup, transport and backend overhead are
not independently measured and must not be presented as model inference time.

## Actual CPU-only smoke check — 8 December 2026

The existing development `voice-ai-service` was updated using the pinned runtime
and cached weights. The check sent 21 requests through the localhost Next.js proxy
and FastAPI backend: 1/2/3-second crops from **one previously generated synthetic
TTS symptom clip per language**. Checksums were verified. No new audio generation,
translation, TTS, GPU inference or language confirmation was requested. The
fictional test session was stopped. This is an integration check, not an unseen
real-speaker accuracy evaluation or a comparison against the previous detector.
The Modal container-list check for the development app returned an empty list
after the test: no CPU or GPU containers were left running.

| Expected language | 1-second crop                         | 2-second crop                     | 3-second crop                     |
| ----------------- | ------------------------------------- | --------------------------------- | --------------------------------- |
| English           | Unsupported guess; held               | English; confirmation required    | English; confirmation required    |
| Mandarin          | HTTP 422: insufficient selected audio | Chinese; confirmation required    | Chinese; confirmation required    |
| Malay             | Unsupported guess; held               | Malay; confirmation required      | Malay; confirmation required      |
| Tamil             | Tamil; confirmation required          | Tamil; confirmation required      | Tamil; confirmation required      |
| Bengali           | Bengali; confirmation required        | Bengali; confirmation required    | Bengali; confirmation required    |
| Tagalog           | Tagalog; confirmation required        | Tagalog; confirmation required    | Tagalog; confirmation required    |
| Indonesian        | Indonesian; confirmation required     | Indonesian; confirmation required | Indonesian; confirmation required |

All 14 two-/three-second crops returned the expected language. Four of seven
one-second crops did so. Twenty requests returned HTTP 200; one returned HTTP 422.
This small, reused synthetic set does **not** establish general language accuracy.

- First/cold HTTP request: **13.307 s**; model acquisition/loading **6.864 s**.
- Warm HTTP median: **2.050 s**, range **1.521–3.394 s**, excluding recording.
- Warm classifier median: **104 ms**, range **62–285 ms**.
- Successful-request preprocessing median: **280 ms**.

Shorter recording does not remove container/model cold starts. The detector still
scales to zero; this change does not keep cloud containers running. Real-speaker
1/2/3-second evaluation, accents and noisy-room checks remain necessary before
changing thresholds or claiming improved accuracy.

## Reproduction and tests

Start the existing real-AI localhost services, then run from the repository root:

```powershell
backend/.venv/Scripts/python.exe backend/deploy/modal/language_detection_verify.py
```

This uses existing ignored `.cache/r2-03` and `.cache/r2-03c` fixtures and saves a
sanitized report to `.cache/local-run/short-language-results.json`. No credentials,
session identifiers or recordings are written to the report.

Backend regression: `cd backend; uv run python -m unittest discover -s tests`.
Frontend: `cd frontend; npm test`, `npm run typecheck`, `npm run lint`.
Tests cover PCM capture/encoding, silence selection, close runner-up scores,
unsupported labels, short input, serialized adaptive probes, bounded retries,
release reuse, failures, cancellation and stale revision protection.

Final local checks passed: **175 backend tests**, **20 frontend tests**, frontend
TypeScript/ESLint and Ruff for the changed Python files.
