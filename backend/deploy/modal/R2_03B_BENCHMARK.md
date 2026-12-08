# R2-03B — Whisper + Qwen modular benchmark

**Experiment COMPLETE. Revised architecture quality gate: FAIL. Do not switch production yet.**

Both models fit on one L4, but the proposed chain does not preserve medical facts
reliably enough. On the 42 evaluation clips, Whisper → Qwen translation preserved
all predeclared facts in **26/42 (61.9%)**; the complete schema/evidence-validated
answer passed in **15/42 (35.7%)**. Critical drug, dose, body-part and polarity
errors occurred, including errors with perfect reference text.

All experiment apps are stopped with **zero tasks**. Conservative configured
compute estimate: **US$0.223**; **US$0.323 including a US$0.10 allowance** for image
building, TTS, storage and transfer. This is below the US$2 additional budget,
before credits; it is an estimate, not an invoice or independently verified Azure
free-tier balance. No subscription, production deployment or GPU upgrade was made.

## What was tested

Run: **8 December 2026, 15:44:58–15:55:17 SGT**,
`ap-BiKBuldrZb3PIARYmLBKqH`. Original 24 clips: development. Evaluation:
24 previously uninferred clips with different facts plus six each in Bengali,
Tagalog and Indonesian. All 66 are fictional Azure TTS, two voices per language.
Original references/audio hashes were unchanged; all WAVs passed integrity checks.

Prompts/schema/validator were frozen before inference, with no subsequent tuning
or retries. [Evidence](../../benchmarks/r2_03b/modular-evidence.json) preserves
every actual output; the [audit](../../benchmarks/r2_03b/modular-review.json) is
bound to its hash. All 132 Whisper calls succeeded; all 440 Qwen calls returned
HTTP 200. One summary was truncated and failed. Prompt-cache reuse was zero.

Both GPU models remained resident throughout both quality batches in the same
session; SpeechBrain used CPU. Whisper received the confirmed source language.
No API/frontend/database integration or TTS playback was tested or implemented.
These are **provisional agent textual judgments**, without independent clinical
or fluent-speaker review. Bengali/Tamil spelling and clarification wording need
review. Tagalog `gamot sa sakit` is ambiguous between pain/illness: that class
check conservatively fails the intended reference, with uncertain model attribution.
Synthetic results do not establish real-speaker or clinical accuracy.

## Per-language results

Each A–G cell is a strict case pass count out of six; all required facts must
survive. Spelling/number-format differences may incur WER without losing meaning;
ambiguous medication names, lost negation and invented facts fail. Rejected
answers remain in the F denominator. See the audit for each judgment.

| Evaluation language | LID | A: Whisper ASR | B: Whisper direct English | C: correct native → Qwen | D: Whisper ASR → Qwen |
| --- | --- | --- | --- | --- | --- |
| English | 5/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| Mandarin | 6/6 | 4/6 | 4/6 | 5/6 | 4/6 |
| Malay | 6/6 | 4/6 | 3/6 | 2/6 | 2/6 |
| Tamil | 6/6 | 4/6 | 2/6 | 2/6 | 2/6 |
| Bengali | 6/6 | 3/6 | 3/6 | 5/6 | 2/6 |
| Tagalog | 6/6 | 6/6 | 3/6 | 3/6 | 4/6 |
| Indonesian | 6/6 | 6/6 | 3/6 | 6/6 | 6/6 |
| **All** | **41/42, 97.6%** | **33/42, 78.6%** | **24/42, 57.1%** | **29/42, 69.0%** | **26/42, 61.9%** |

| Evaluation language | E: correct English → extraction | F: validated patient answer | G: correct English decision + wording | G: pipeline decision + wording | H: faithful to supplied record | H: correct patient intent |
| --- | --- | --- | --- | --- | --- | --- |
| English | 4/6 | 4/6 | 5/6 | 6/6 | 4/4 | 2/4 |
| Mandarin | 4/6 | 1/6 | 5/6 | 5/6 | 3/4 | 0/4 |
| Malay | 4/6 | 1/6 | 5/6 | 2/6 | 3/4 | 0/4 |
| Tamil | 4/6 | 1/6 | 5/6 | 5/6 | 3/4 | 1/4 |
| Bengali | 4/6 | 1/6 | 5/6 | 4/6 | 4/4 | 1/4 |
| Tagalog | 4/6 | 3/6 | 5/6 | 4/6 | 1/4 | 0/4 |
| Indonesian | 4/6 | 4/6 | 5/6 | 6/6 | 3/4 | 2/4 |
| **All** | **28/42, 66.7%** | **15/42, 35.7%** | **35/42, 83.3%** | **32/42, 76.2%** | **21/28, 75.0%** | **6/28, 21.4%** |

E isolates extraction using correct English; repeated references are correlated.
F requires faithful translation, correct fields, accepted guards and completeness.
G includes decision, relevance, neutrality and patient language. H tests four
separate summary contexts per language. Faithfully repeating a bad F record is
not a correct patient history; the two H columns distinguish these outcomes.

LID's one error was English → Welsh, score 0.489. Correct Bengali medication
scored 0.678. Both need confirmation under the uncalibrated 0.75 heuristic;
the other 40 predictions were correct and above it. English alone was 83.3%.

The three new languages exist in the cached SpeechBrain label map. Azure's
regional voice list and actual synthesis succeeded with Bengali
`bn-BD-NabanitaNeural`/`PradeepNeural`, Filipino/Tagalog
`fil-PH-BlessicaNeural`/`AngeloNeural`, and Indonesian
`id-ID-GadisNeural`/`ArdiNeural`: **18/18 HTTP 200**, 1,157 source characters.
Published model support is documented in [setup](R2_03B_SETUP.md); it does not
establish medical accuracy.

## Failures and supported root causes

Every failed case has expected facts and actual output in
[the failure appendix](R2_03B_FAILURES.md). Representative critical errors:

| Input/stage | Expected | Actual | What this establishes |
| --- | --- | --- | --- |
| Correct Tagalog text → Qwen, C | Metformin **500 mg** twice daily | **5,000 mg** twice daily | Translation can fail without any ASR error. D retained 500 after Whisper wrote numerals. |
| Correct Tamil text → Qwen, development C | Metformin **500 mg** | **100 mg** | Text translation has a numerical failure independent of ASR. |
| Correct Malay text → Qwen, C | Right **ankle**, no cough | Right **book**, no cough | The native compound was mistranslated even with correct text. |
| Tamil pipeline, D | No regular medicines; **ibuprofen allergy** | Prescribed medicines; **oxycodone every other day** | Severe invented medicine/regimen; both ASR and translation are implicated. |
| Bengali pipeline, D | Penicillin causes **rash** | Penicillin causes **wheezing** | C was correct while D failed after altered ASR spelling. |
| Correct English/English pipeline, E/F | Name/dose **unknown**, possible use | Medicine/dose **negative/none** | Extraction fails independently of multilingual translation. |
| Incomplete answers, E/F | Dose **not provided** | Dose `none`, `every day`, `several`, or `one` | Missingness, frequency and quantity are confused. |

Guards accepted **36/42**, but only **15/42** passed patient-intent checks.
They wrongly accept “do not know” as absence and frequency as dose, while missing
“haven't” falsely rejects a correct cough negative. Source quotation does not
prove truth or field relevance. **The experimental validator is unsafe for
production.** Instrumentation fixes did not alter prompts or quality scores.

Correct-English G missed **all seven** incomplete cases. Pipeline G detected
all seven, but only **4/7** questions passed wording checks; seven complete cases
also triggered clarification after translation corruption. Problems included
repeated known frequency, garbled/mixed language and irrelevant condition questions.
Summaries propagated wrong records and introduced additional state contradictions.

## Comparison with available MERaLiON results

Same original 24 audio files; MERaLiON numbers are from the
[existing Q4 report](R2_03_BENCHMARK.md). Prompts/designs differ: this is not a
controlled quantization comparison. No new MERaLiON Q8/10B inference was run.

| Development language | MERaLiON Q4 ASR | Whisper ASR | MERaLiON Q4 direct English | Whisper direct English | Whisper → Qwen English |
| --- | --- | --- | --- | --- | --- |
| English | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| Mandarin | 6/6 | 5/6 | 2/6 | 3/6 | 5/6 |
| Malay | 5/6 | 6/6 | 1/6 | 3/6 | 5/6 |
| Tamil | 4/6 | 3/6 | 1/6 | 0/6 | 1/6 |
| **All** | **21/24** | **20/24** | **10/24** | **12/24** | **17/24** |

Development E/F passed 16/24 and 12/24; reference/pipeline G 20/24 and 23/24;
H source fidelity 11/16. Improvements did not produce a passing evaluation gate.
Qwen was already Q8; more precision alone is not an evidenced fix.

## Latency, memory and cost

Warm evaluation component time, seconds; p95 is nearest-rank. Per-language p95
with six clips is the maximum. No failed/rejected case is removed from timings.

| Component | Median | P95 |
| --- | --- | --- |
| CPU LID | 0.077 | 0.086 |
| A: Whisper ASR | 0.604 | 1.512 |
| B: Whisper direct translation | 0.522 | 0.577 |
| C: Qwen translation of reference | 0.353 | 0.461 |
| D: Qwen translation of ASR | 0.345 | 0.456 |
| E: extraction of reference | 2.067 | 2.987 |
| F: pipeline extraction | 2.154 | 3.188 |
| G: pipeline completeness/clarification | 0.305 | 1.485 |
| H: summary | 1.449 | 4.323 |
| **A + D + F component sum** | **3.205** | **4.540** |
| **A + D + F + G component sum** | **3.712** | **5.815** |

| Evaluation language | Core median / P95 | With G median / P95 |
| --- | --- | --- |
| English | 2.817 / 3.999 | 3.311 / 4.304 |
| Mandarin | 2.923 / 4.180 | 3.388 / 4.485 |
| Malay | 2.898 / 4.131 | 3.592 / 4.514 |
| Tamil | 3.639 / 5.119 | 4.612 / 5.837 |
| Bengali | 4.097 / 5.510 | 4.991 / 6.310 |
| Tagalog | 2.874 / 4.187 | 3.457 / 4.490 |
| Indonesian | 2.994 / 4.374 | 3.421 / 4.679 |

Cold initialization: **16.299 s**, including Whisper load 3.646 s and Qwen readiness
4.285 s. First RPC: 223.005 s including 196.123 s batch work; derived non-batch
overhead 26.882 s includes provisioning/transport, not a directly timed readiness
RPC. Evaluation reused that session: 357.991 s RPC including 353.332 s work.

The original two-second idle window caused the final probe to use an empty
replacement session; its memory numbers are excluded. A separate seven-clip
profiling pass (`ap-ddU4bqqbX9XpQ43ZJ7vxza`, longest clip per language) measured
**9,732.7 MiB process-tree RSS / 9,844 MiB VRAM**, with both models resident.
These are profiling peaks, not recovered full-run peaks. Sampling is every
0.5 s; shared RSS pages can be double-counted. Its same-session probe confirmed
14 Whisper/21 Qwen requests; logs show 37/37 Qwen layers on GPU. Profiling is
excluded from accuracy. Future runs save telemetry before returning results,
use a 60-second idle window and check session identity.

**Full-system latency is unverified:** sums omit upload, conversion, database,
TTS and playback startup. Assuming a fixed one-second overhead gives illustrative
core median/P95 **4.205/5.540 s**, or **4.712/6.815 s** with G, not measured
application percentiles. Core median already misses three seconds. Summary
maximum: **5.049 s**, including the truncated output.

Cost rate: L4 US$0.74/hour + four CPUs × US$0.0473 + 16 GiB × US$0.008 =
**US$1.0572/hour**. Entire GPU app intervals are priced conservatively; CPU jobs
use configured requests. US$0.223 also includes superseded CPU failure intervals.
The US$0.10 allowance is a reserve, not an Azure tariff. Weights are cached on the
existing Volume; neither inference run downloaded weights.
Retaining the additional 6.865 GiB cache costs about **US$0.62/month** at the
recorded US$0.09/GiB-month storage rate, before credits; that ongoing retention
is separate from the completed experiment estimate. Weights were preserved.

## Quality gates and recommendation

| Gate | Result | Evidence |
| --- | --- | --- |
| LID ≥90% overall | **PASS** | 41/42; English subgroup is only 5/6 |
| Medical English preservation ≥90% | **FAIL** | D 26/42; only English/Indonesian reach 6/6 |
| Validated patient-answer preservation ≥90% | **FAIL** | F 15/42; no language reaches 90% |
| No invented medical facts / correct state distinctions | **FAIL** | Drug/regimen, body-part, dose and unknown/none errors |
| Relevant local-language incomplete-answer handling | **FAIL** | G reference 35/42; pipeline G 32/42 |
| Summary source fidelity ≥90% | **FAIL** | 21/28; patient-intent fidelity only 6/28 |
| Warm LID ≤2 s | **PASS** | P95 0.086 s |
| Combined median ≤3 s / P95 ≤6 s | **FAIL** | Core median 3.205 s; full playback remains unverified |
| Summary ≤10 s | **PASS for time** | Maximum 5.049 s; quality/truncation still fail |
| Both models resident on one L4 | **PASS** | 9,844 MiB measured VRAM in combined profiling |
| Additional estimated spend ≤US$2 | **PASS on estimate** | US$0.323 including reserve |
| GPU shutdown | **PASS** | All experiment apps stopped, zero tasks |

**Recommended production decision: do not approve this exact pipeline yet.**
Retain Whisper ASR as a candidate with source traceability and human verification.
Before adoption, evaluate a better-performing translator and fix field-role,
negative/unknown/missing, medicine/dose and contraction validation. Use reviewed
clarifications and a deterministic summary fallback. Retest on new fluent-reviewed
recordings. These are recommendations only; no subsequent checkpoint was implemented.

[Setup, pins, licences and reproduction](R2_03B_SETUP.md) ·
[Every failed case](R2_03B_FAILURES.md) ·
[Offline evaluator](../../benchmarks/r2_03b/evaluate_modular.py)
