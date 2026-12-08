# R2-01 Azure Speech smoke test

This is an isolated connectivity and synthesis test, not the application TTS
adapter or a completed clinical-language evaluation. It does not deploy a
persistent app, expose an endpoint, allocate a GPU, or download model weights.

## Setup

- The backend uses its existing Python 3.13 `.venv` and `uv.lock`; Modal SDK 1.7.0
  is recorded in `backend/pyproject.toml`. No additional package is needed.
- Modal CLI authentication and the named secret `azure-speech` were verified via
  the Modal API. The secret supplies `SPEECH_KEY` and `SPEECH_REGION` only inside
  the temporary container. No credential values are written to project files.
- Modal spend-limit configuration, Azure for Students activation and Speech
  resource creation were reported by the project owner. This test does not
  independently verify balances, pricing tiers, or configured billing caps.
- The owner explicitly approved minimal CPU and Azure TTS usage for this test.

The secret/key names above reflect the current setup. They differ from the future
production secret names illustrated in BUILD; no production integration is added.

## Run from the repository root (PowerShell)

```powershell
cd backend
uv sync --locked
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
uv run modal run deploy/modal/azure_tts_smoke.py
```

UTF-8 avoids Windows console failures when Modal prints checkmarks. Each invocation
uses a temporary Modal app with one function: 0.125 CPU, 256 MiB RAM, no GPU, at
most one container, zero minimum containers, two-second idle scale-down, a
120-second function timeout and no automatic retries. Short-lived CPU use and
Azure synthesis can consume credits or incur charges; do not run repeatedly
without a reason.

The function makes one regional voice-list GET, one STS token exchange, and one
synthesis POST for each available language. HTTP requests have 15-second socket
timeouts and a 4 MiB response limit. Same-locale GA neural voices are preferred as
alternatives if a candidate is absent, then GA neural voices for the same language.
The script does not retry another voice after a synthesis failure.

Four short fictional prompts are embedded in `azure_tts_smoke.py`. They contain no
patient data and are not reviewed questionnaire translations. Azure receives only
these prompts. Request headers, credentials, Azure tokens, error bodies and raw
exception messages are never printed or returned.

## Output and interpretation

Each invocation creates a new ignored directory under
`.cache/azure-tts-smoke/<UTC timestamp>/` at the repository root, containing:

- `en.wav`, `zh.wav`, `ms.wav`, `ta.wav` for successful responses.
- `report.json` with sanitized HTTP statuses, availability, selected voice,
  synthesis request latency, audio size and duration.

Output is 16 kHz, 16-bit mono PCM WAV so Python's standard library can validate it
without an extra decoder dependency. A successful sample must have HTTP 200, valid
WAV structure, the requested PCM format, nonempty frames and nonzero PCM data.
The process exits unsuccessfully unless all four samples pass these checks.

Latency is elapsed wall time around each full HTTPS synthesis request, including
connection setup and reading the response. It excludes Modal startup, voice-list
retrieval, token exchange and saving the file locally. These single measurements
are smoke-test observations, not latency benchmarks.

Listen to every file manually to assess pronunciation, language and clipping.
Successful synthesis does not establish clinical suitability or translation
accuracy. Only this access/TTS subset of R2-01 is checked; remaining credits and
caps still need documented owner verification before marking the checkpoint done.

## Observed results — 8 December 2026, 12:10 SGT

The actual Modal run succeeded. Voice-list HTTP status was **200** (895 voices;
2,072.0 ms), and the STS token exchange returned **200**. All four requested
candidate voices were present, so no alternative voice was necessary.

| Language | Selected candidate (available) | Synthesis HTTP | Request latency | Audio duration | File size |
| --- | --- | --- | --- | --- | --- |
| English | `en-SG-LunaNeural` | 200 | 1,502.3 ms | 2.750 s | 88,044 bytes |
| Mandarin | `zh-CN-XiaoxiaoNeural` | 200 | 2,909.0 ms | 2.575 s | 82,444 bytes |
| Malay | `ms-MY-YasminNeural` | 200 | 1,662.2 ms | 3.587 s | 114,844 bytes |
| Tamil | `ta-SG-VenbaNeural` | 200 | 1,489.7 ms | 2.103 s | 67,346 bytes |

Samples and the sanitized JSON report are saved locally in
`.cache/azure-tts-smoke/20261208T041027244420Z/` at the repository root. Each local
file was reopened and validated against the remote report, including file size,
PCM format and nonempty/nonzero audio data. Manual listening remains pending.

The successful app `ap-81s0MLLFYmt7efAaya5NhF` was confirmed stopped with zero tasks.
The CLI timed out waiting for final logs, but returned exit code zero; the saved
audio and a separate read-only app-state check establish success and shutdown.
An initial Windows console-encoding failure occurred before any function ran and
left an empty ephemeral app; it was stopped explicitly during cleanup.

References: [Azure Speech REST API](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech),
[Modal Secrets](https://modal.com/docs/guide/secrets).
