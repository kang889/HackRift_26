# R2-03C setup and evidence

Isolated experiment only; no production entrypoint or shared API contract changed.
The candidate failed quality gates: see [results](R2_03C_BENCHMARK.md).
BUILD and TEAM_PLAN document it as an unapproved candidate, as requested.

## Model and dependency pins

| Component | Immutable revision | Licence / official reference |
| --- | --- | --- |
| Qwen3-8B Q4_K_M, official GGUF | `7c41481f57cb95916b40956ab2f0b139b296d974` | [Qwen official GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF), Apache-2.0 |
| Existing Qwen3-4B-Instruct-2507 Q8_0 | `e6f794d44f9395d0184a966c27b5ae99ea356fcb` | [GGUF conversion](https://huggingface.co/ggml-org/Qwen3-4B-Instruct-2507-Q8_0-GGUF), Apache-2.0 |
| Existing Whisper Large V3 FP16 | `edaa852ec7e145841d8ffdb056a99866b5f0a478` | [Systran conversion](https://huggingface.co/Systran/faster-whisper-large-v3), MIT distribution metadata; [upstream](https://huggingface.co/openai/whisper-large-v3) Apache-2.0 model-card metadata |
| Existing SpeechBrain VoxLingua107 | `0253049ae131d6a4be1c4f0d8b0ff483a0f8c8e9` | [Official model](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa), Apache-2.0 |
| Existing llama.cpp b8762 | `073bb2c20b5b2c919469653214aaa1a9895816a2` | [Source/licence](https://github.com/ggml-org/llama.cpp/tree/b8762), MIT |

8B file: `Qwen3-8B-Q4_K_M.gguf`, **5,027,783,488 bytes**, SHA-256
`d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785`.
All Whisper/4B file hashes are in
[`model-pins.json`](../../benchmarks/r2_03c/model-pins.json).
CPU preparation verifies hashes and commits `/models/r2-03c-manifest.json` to
existing `voice-survey-models`. It preserves earlier manifests and weights.
Startup checks the manifest, sizes and GGUF header, uses local paths/offline
Hugging Face settings, and does not redownload weights. Full SHA-256 verification
is done during preparation, not every startup.

No new Python dependency was added. The existing isolated Python 3.11 runtime
and hash-pinned `requirements-models.lock` / `requirements-whisper.lock` are reused:
SpeechBrain 1.0.3, Torch 2.5.1+cpu, faster-whisper 1.2.1, CTranslate2 4.6.0,
cuBLAS 12.4.5.8, cuDNN 9.1.0.70, NumPy 1.26.4, huggingface-hub 0.36.0.
The existing immutable CUDA 12.4.1 image digest ends in
`5645fec64549cc35930eee9d85aafd2b0006c0c3f22632be5a1d85e2604e9749`.
NVIDIA runtime licence terms apply. Azure is a proprietary hosted service.
Language availability does not establish medical accuracy.

Whisper uses CUDA `float16`, beam 5 and the pinned library defaults, with known
confirmed language, independent contexts, no VAD/hotword/reference prompt.
This is Large V3, not Turbo. Qwen uses all layers on GPU, context 4096, one slot,
four CPU threads, `--jinja`, JSON-schema constraints and
`chat_template_kwargs.enable_thinking=false`. Temperature 0, top-p .8, top-k 20,
min-p 0, seed 42, max 512 output tokens, no prompt cache. Temperature 0 follows
the user's deterministic experiment requirement; it differs from Qwen's general
non-thinking sampling recommendation. [Official thinking-mode guidance](https://huggingface.co/Qwen/Qwen3-8B).

## Azure configuration

Keep the Translator key/region/endpoint together in Modal secret
`azure-translator`, environment `main`; do not put values in source or reports.
Use the [official v3 Translate API](https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/reference/v3/translate)
with JSON `[{"Text":"..."}]`, explicit source language and `to=en`.
The client accepts documented global/regional/custom HTTPS endpoint formats,
rejects credentials in URLs and redirects, and omits error response bodies.
Region authentication follows the resource type. English makes no request.
Codes map Mandarin to `zh-Hans` and Tagalog to `fil`; other tested codes are
`ms`, `ta`, `bn`, `id`. Availability is verified through the public languages API.
The existing `azure-speech` secret is used only for synthetic fixtures.

## Files and safe reproduction

- `benchmarks/r2_03c/`: extraction schema, Translator client, number/unit checks,
  experimental validation, draft multilingual templates, fixtures, runtime and
  offline evaluator. No production service adapter.
- `deploy/modal/hybrid_*.py`: CPU smoke/download/fixture jobs and temporary L4
  benchmark. GPU: L4, CPU 4, memory 16,384 MiB, min 0/max 1, scaledown 60 s,
  timeout 1,500 s, retries 0; internal batch guard 1,350 s.
- `.cache/r2-03c/audio/`: ignored WAV recordings; not committed. Remote fixture
  cache: `/models/benchmark-fixtures/r2-03c/`.
- Remote per-case durable result: `/models/benchmark-results/r2-03c/report.json`.
  Use a detached run to survive a lost CLI connection. On completion, explicitly
  stop its app; the runtime also terminates the model process in `finally`.

**Offline scoring needs no cloud use, model weights or recordings.** From `backend`:

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
uv sync --locked
uv run python -m benchmarks.r2_03c.evaluate
uv run python -m unittest discover -s tests -q
uv run ruff check benchmarks model_runtime modal_app.py deploy/modal tests
```

The evaluator uses `.cache/r2-03c` when available, otherwise portable
`benchmarks/r2_03c/evidence/`. `review.json` binds every explicit semantic judgment
to the exact SHA-256 of actual outputs. It rejects changed outputs, missing case
audits and incomplete runs. Scores are written to ignored cache; the failure
appendix is reproducible. Evidence contains only fictional text, metrics,
revisions and shutdown metadata—no credentials, model weights or audio.

For a **separately authorised** future paid reproduction, the entrypoints are:

```powershell
uv run modal run deploy/modal/hybrid_translator_smoke.py
uv run modal run deploy/modal/hybrid_prepare.py --budget-usd 2
uv run modal run deploy/modal/hybrid_fixtures.py --budget-usd 2
uv run modal run --detach deploy/modal/hybrid_models.py --budget-usd 2
# Fetch durable progress/result without rerunning inference:
uv run modal volume get voice-survey-models /benchmark-results/r2-03c/report.json ../.cache/r2-03c/progress.json --force
# Stop the app ID printed by that new run:
uv run modal app stop --yes <app-id>
uv run modal app list --json
```

The numeric flag is an acknowledgement/timeout guard, **not an account-wide
billing limiter**. Do not repeat this experiment under the already-used budget.
Existing regression WAVs and verified prior ASR evidence are prerequisites;
the original 66-clips must not be silently regenerated for an identical-input
comparison. Reusing fresh fixtures is a regression rerun, not a new holdout.
Any future quality changes need a new freeze, report and unseen evaluation set.

Validation: **32 local tests passed**, Ruff lint and formatting checks passed.
An initial sandbox run could not access four old artifact tests' temporary
directories; the unchanged full suite passed with the required filesystem access.
Unit tests validate implementation behavior, not patient correctness. Independent
fluent/clinical template review, physical-RAM profiling, a clean 8B cold start
and a full-system/multi-question benchmark remain unverified.
