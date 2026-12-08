# R2-03B modular experiment setup

This is an isolated experiment, not an approved production architecture change.
BUILD, TEAM_PLAN, FastAPI/Next.js features and shared API contracts are unchanged.
No R2-04+ checkpoint is implemented.

## Models, compatibility and licences

| Component | Immutable revision / runtime | Documentation and licence |
| --- | --- | --- |
| SpeechBrain VoxLingua107 | Existing `0253049ae131d6a4be1c4f0d8b0ff483a0f8c8e9`; SpeechBrain 1.0.3, Torch 2.5.1+cpu | [Model card](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa), Apache-2.0 |
| Whisper Large V3 FP16 | Systran conversion `edaa852ec7e145841d8ffdb056a99866b5f0a478`; faster-whisper 1.2.1, CTranslate2 4.6.0 | [Conversion and FP16 format](https://huggingface.co/Systran/faster-whisper-large-v3), MIT distribution metadata; [upstream model card](https://huggingface.co/openai/whisper-large-v3), Apache-2.0 metadata |
| Qwen3-4B-Instruct-2507 Q8_0 | ggml-org conversion `e6f794d44f9395d0184a966c27b5ae99ea356fcb`; upstream documentation revision `cdbee75f17c01a7cc42f958dc650907174af0554` | [GGUF conversion](https://huggingface.co/ggml-org/Qwen3-4B-Instruct-2507-Q8_0-GGUF), [upstream](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), Apache-2.0 |
| llama.cpp | Existing b8762 `073bb2c20b5b2c919469653214aaa1a9895816a2` | [MIT licence](https://github.com/ggml-org/llama.cpp/blob/b8762/LICENSE) |
| CUDA/cuDNN | Existing immutable CUDA 12.4.1 base; cuBLAS 12.4.5.8, cuDNN 9.1.0.70 | NVIDIA CUDA/cuDNN licence terms apply |

The CPU-only preparation job verifies file sizes and SHA-256 against
`benchmarks/r2_03b/modular-pins.json`. It writes a separate verified manifest and
preserves the original R2-02 manifest and MERaLiON weights. Inference checks that
manifest, sizes and GGUF magic, uses local paths and enables Hugging Face offline
mode. It never calls a weight-download API during startup.

The tested inference image adds hash-pinned dependencies from
`requirements-whisper.lock` to the existing compiled native image. The small
`runtime_image` export in `modal_app.py` exposes the image before local source
mounts so Modal can extend it; the original smoke-test image/configuration is
otherwise unchanged. Dependencies are isolated from the backend's Python 3.13
environment. The image uses Python 3.11 and CPU Torch; Whisper uses CTranslate2
on CUDA, and Qwen uses a separate CUDA llama-server process in that container.

Whisper uses `compute_type=float16`, beam size 5 and the other faster-whisper
1.2.1 defaults, including its temperature fallback schedule. Each clip has an
independent decoder context; VAD and hotword/reference prompts are disabled.
The known source language is supplied, modelling a confirmed language rather
than testing Whisper automatic detection. Transcription and direct English
translation are separate calls. The model is **Large V3, never Turbo**.

Qwen uses its non-thinking Instruct-2507 variant, the GGUF chat template, all
decoder layers on GPU, context 4096 and one slot. Sampling follows its model card:
temperature 0.7, top-p 0.8, top-k 20, min-p 0; seed 42 is recorded. Output limits
are 256 translation/summary, 512 extraction and 160 clarification tokens. These
short-task limits differ from the card's general 16,384-token recommendation;
truncation is a failure, never silently retried. Schema-constrained JSON uses
the [pinned llama-server response_format API](https://github.com/ggml-org/llama.cpp/blob/073bb2c20b5b2c919469653214aaa1a9895816a2/tools/server/README.md).

## Language coverage and fixtures

Whisper's multilingual tokenizer lists all seven languages. SpeechBrain's actual
cached label map includes `bn: Bengali`, `tl: Tagalog` and `id: Indonesian`.
[Qwen's published language list](https://qwenlm.github.io/blog/qwen3/) includes
all seven; this is a family-level capability claim, not evidence of medical
accuracy. Qwen is text-only in this experiment. Azure is a proprietary hosted
TTS service; [documented voice availability](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=text-to-speech)
is additionally checked by the regional voice-list endpoint and successful
synthesis using the existing `azure-speech` secret. No key/token is returned.

The original 24 clips are the development set. An additional 24 previously
uninferred clips with different clinical facts plus six each in Bengali,
Tagalog and Indonesian form the 42-clip evaluation set. This split is frozen
before inference; no prompt is tuned against the evaluation outputs.

All clips are fictional Azure neural TTS, 16 kHz mono 16-bit PCM. Two voices per
language are used. References are agent-authored synthesis input and English
meanings, without independent fluent-speaker or clinical review. Hashes,
durations, WAV format and unchanged original references are verified before
inference. ASR-reference differences are audited after inference; this does not
replace independent listening review. Additional-language scenarios share the
original six semantic patterns, so samples are correlated and coverage is narrow.

## Reproduce locally

From `backend`, with the existing authenticated `.venv` and `uv.lock`:

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
uv sync --locked

# CPU-only; reuse verified cached weights and existing model Volume.
uv run modal run deploy/modal/modular_prepare.py --budget-usd 2

# Reuse the ignored .cache/r2-03 audio. If absent, generate a new experiment set.
# This regenerates audio only when the original local cache is missing:
# uv run modal run deploy/modal/benchmark_fixtures.py
# Similarly, the fresh 24 clips live in .cache/r2-03-repair:
# uv run modal run deploy/modal/repair_fixtures.py

# CPU-only additional 18; reuses its verified cache if already present.
uv run modal run deploy/modal/comparison_fixtures.py --budget-usd 2

# Optional CPU-only image compatibility check.
uv run modal run deploy/modal/modular_models.py --budget-usd 2 --check-image

# One temporary L4 lifecycle: development then frozen evaluation, both resident.
uv run modal run deploy/modal/modular_models.py --budget-usd 2
uv run modal app list --json
```

Do not run the superseded `comparison_models.py` or `comparison_whisper.py`
entrypoints for this experiment. No comparative MERaLiON GPU run was started.
The superseded CPU apps were stopped after an import-packaging failure; their
completed local metadata/configuration and all existing cached weights remain.

The budget argument records authorization; it does not configure a Modal billing
cap. The experiment uses one L4, 4 CPUs, 16 GiB RAM, min 0/max 1, no retries and
an 1,800-second per-method timeout, with an additional elapsed-time guard.
CPU preparation is bounded to 900 seconds. Stop the app explicitly after an
interruption: `uv run modal app stop --yes <experiment-app-id>`. Never deploy it.
Inspect actual app states after completion. The US$2 limit includes new compute
and synthetic TTS usage; reported costs are estimates before credits, not invoices.

The first quality run used a two-second idle window, so a probe after returning
the large result started an empty replacement session. Its final memory numbers
are not inference telemetry. A separate instrumentation-only replay of the longest
clip per language captured simultaneous-residency RAM/VRAM and closed models
within the same RPC. Prompts and quality results were unchanged. The reusable
runner now uses a 60-second idle window, snapshots resources before returning
batch output, and rejects a replacement-session warm probe. The original frozen
runtime source is retained in the portable evidence package.

## Interpretation

Stages A/B isolate Whisper; C uses correct native text; D uses Whisper's actual
transcript; E uses correct English text; F extracts from D with evidence guards.
G tests completeness and generated local-language clarification twice, using
correct English and the pipeline English respectively. H summarizes only
schema/evidence-accepted F answers; rejected answers become explicit unresolved
items. Separate fictional scenarios are never combined into contradictory
patient histories. Summary fidelity to its input is scored separately from
upstream correctness against patient intent.

Evidence guards enforce JSON shape, source quotation, explicit negative/unknown
markers and missing fields. They do not establish translation truth, medical
correctness, field/evidence semantic alignment or fluent clarification wording.
Rejected cases remain in the accuracy denominator. Only an explicit textual
audit bound to the exact raw-output hash can produce semantic accuracy scores.
Synthetic results do not establish real-speaker or clinical readiness.

Offline audit/scoring, with no cloud calls:

```powershell
uv run python -m benchmarks.r2_03b.evaluate_modular
uv run python -m unittest discover -s tests -p test_modular_benchmark.py
```

The evaluator restores missing text-only evidence files from
`benchmarks/r2_03b/modular-evidence.json` and rejects a raw-output hash different
from the explicit audit. It never restores audio or weights. Re-synthesized audio
is a new experiment and requires a new audit; do not reuse recorded scores.
