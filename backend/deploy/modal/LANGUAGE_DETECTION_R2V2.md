# r2v2: non-training language detection improvements

These changes run on the `r2v2` branch. They do not retrain SpeechBrain, download
weights, change supported languages, deploy production, or automatically retain
recordings. Existing API contracts and explicit language confirmation remain.

## What changed

- Browser capture still requests echo cancellation/noise suppression and now also
  requests automatic gain control as an optional browser constraint. Browsers may
  ignore unsupported requests; this is not a guarantee of noise removal.
- Local activity estimation excludes DC offset and requires 60 ms of continuous
  energy before a bump/click contributes to the recording budget. Active sound is
  still an energy heuristic, not verified speech.
- First probes still start at about 1.2 s of active sound, followed by cumulative
  2.4/4.2 s if uncertain, with three requests/eight seconds maximum. Releasing a
  usable 0.8–1.0 s phrase can trigger a probe; success at this length is not promised.
- A recoverable HTTP 422 from a short probe permits continued capture while held.
  Releasing without more usable sound does not send the same failed clip again.
- CPU LID preprocessing removes DC/low rumble with a 70 Hz one-pole high pass.
  It ignores isolated active runs shorter than 60 ms, estimates a lower-energy
  background, and prefers sustained foreground sound about 4 dB above that floor.
  If there is no usable quiet reference, it falls back to the absolute energy
  gate, allowing continuous voices and noisy rooms rather than rejecting them all.
- Selection remains one contiguous window of at most five seconds with 100 ms
  edge padding; internal pauses/phonemes are not concatenated or individually
  gated. Minimum usable activity is 0.6 s within at least 0.8 s of selected audio.
  Only LID audio is filtered; questionnaire transcription audio is unchanged.
- A sample with at least 10% saturated input samples may still produce a possible
  label, but requires manual choice. No supported label is silently confirmed.

Steady music/noise can still pass these heuristics. This is not a trained VAD,
an SNR guarantee or a clinical/device accuracy claim. Manual selection stays
available without a recording. Noisy environments are not categorically blocked.

## Confidence policy

`app/language_policy.py` defines validated, versioned suggestion/fallback rules:

| Active sound | Top score | Top-two margin |
| --- | --- | --- |
| At least 1.6 s | 0.75 | 0.15 |
| Under 1.6 s | 0.85 | 0.20 |

These defaults are conservative engineering choices, **not feedback-calibrated
probabilities**. The longer-sample baseline is unchanged. Stricter short checks
may increase retries; patient confirmation is always required. Unsupported labels
remain unsupported and scores are never renormalized to the seven languages.

`CpuBackends` accepts `LID_POLICY_PATH` in the **internal CPU gateway environment**.
The JSON file must be available inside that runtime image/mount. Setting this on
Next.js or the public API does not reconfigure the remote classifier. Example:

```json
{"version":1,"policy":{"threshold":0.75,"min_margin":0.15,"short_threshold":0.85,"short_margin":0.2,"short_seconds":1.6}}
```

Invalid/missing configured files fail explicitly; they never silently lower the
confidence requirements. A file change takes effect on a fresh gateway worker.

## Offline tuning from reviewed feedback

Automatic opt-in audio/feedback collection is not implemented here. Do not treat
form completion or a confirmation click as independently verified ground truth.
Use consented non-patient recordings with fictional content and reviewed language
labels. Keep raw recordings/medical answers out of calibration JSON and Git.

Use one pinned model revision and this preprocessing version. Include successes,
corrected mistakes, uncertain results and unsupported-language controls. Use
different speakers in `development` and `evaluation`; never optimise against the
evaluation set. The tool checks disjoint pseudonymous IDs, not real identities.
Each record contains:

```json
{"detector_version":"r2v2","model_revision":"actual-pinned-revision","split":"development","speaker_id":"pseudonymous-speaker-01","reviewed":true,"expected_language":"zh","predicted_language":"ms","score":0.78,"runner_up_score":0.12,"speech_seconds":1.4}
```

`expected_language` accepts the seven codes or `other`. Predicted unsupported codes
are retained. Supply only samples eligible for a suggestion by the signal checks
(not clipped/insufficient audio). Model scores must come from actual inference,
not the examples above. At least ten samples per supported language per split
are required; this is an input guard, not proof of statistical sufficiency.

From `backend/`, run on a JSON array of records:

```powershell
.venv/Scripts/python.exe -m app.language_calibration path/to/feedback.json
```

The tool selects thresholds using development records only, then reports held-out
raw classification accuracy, suggestion accuracy, wrong suggestions, coverage and
per-language results. Rejecting everything cannot pass. The candidate can FAIL on
evaluation; it is never automatically activated. Sparse/biased samples cannot
establish general accuracy even if the reported gate passes. Broader real-speaker,
accent, mixed-language, microphone and noisy-room evaluation remains necessary.

Review a candidate before configuring `LID_POLICY_PATH`. Threshold tuning changes
when to ask for help; it does not improve the model's raw classification outputs.

## Validation

Focused tests: `tests/test_language_improvements.py`, `tests/test_audio_language.py`
and `frontend/lib/adaptive-language.test.ts`. They cover DC/click rejection,
steady noise plus foreground selection, preserved pauses, short phrases, rumble,
clipping, policy validation, CPU-gateway policy loading, feedback leakage, held-out
failure reporting, bounded probes, cancellation and retry/release races.

Service test PCM was changed from a constant DC value to an oscillating test
signal. It remains explicitly artificial and does not measure language accuracy.
No detector improvement should be claimed from mocked classifier tests alone.

Local verification on 9 December 2026: 211 backend tests ran (207 passed, four
database tests skipped), 45 frontend tests passed, and TypeScript, ESLint and the
production build passed. Ruff passed for the changed Python files; the full
repository Ruff check still reports five unrelated long docstrings in existing
PostgreSQL/HTTP connection-pool edits, which were preserved.

Fourteen signal-only checks also passed using SHA-256-verified cached synthetic
fixtures (one per language), each tested as a two-second crop and with deterministic
added noise plus a leading background segment. Clean selection took 10–13 ms;
noise-added selection took 24–26 ms on this machine. These are preprocessing times,
not inference or end-to-end latency. No model inference, cloud/GPU calls, new TTS,
downloads or deployment were performed. Real-speaker/noisy-room accuracy remains
unverified; no feedback-calibrated policy has been activated.

References: [browser gain control](https://developer.mozilla.org/en-US/docs/Web/API/MediaTrackConstraints/autoGainControl),
[SpeechBrain model card](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa).
