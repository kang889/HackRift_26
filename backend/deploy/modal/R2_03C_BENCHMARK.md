# R2-03C — Hybrid pipeline benchmark

**8 December 2026, SGT. Experiment completed; quality gate FAIL. Do not adopt this candidate as the production default.** No R2-04–R2-09 work was started. All experimental apps are stopped with zero tasks.

## What was tested

CPU SpeechBrain → confirmed-language Whisper Large V3 FP16 → Azure Translator v3.0 (English bypass) → one Qwen3-8B Q4_K_M extraction → experimental validation → deterministic clarification/summary. Whisper and Qwen remained resident together on one L4. Qwen thinking was disabled; temperature 0 and constrained JSON were used.

The existing Volume, CUDA runtime and cached Whisper/4B weights were reused. Only the pinned 8B file was downloaded, by a CPU job with SHA-256 verification. The 4B Q8 model and 8B Q4 model also received **identical correct English inputs with the same improved schema**. All 157 extraction calls returned HTTP 200, complete JSON and no observed thinking output. Correct JSON did not imply correct medical meaning.

Azure authentication succeeded after the secret was corrected: **36 non-English smoke requests returned HTTP 200**, with six English bypasses. Public language availability includes all seven languages. The completed benchmark's 192 non-English translation requests also returned 200. No credentials are included in evidence.

## Method and limitations

- **Regression: 66 previous recordings.** Reused their verified, unchanged Whisper transcripts and prior ASR judgments; newly ran Azure and extraction. Cached ASR timings are excluded from new pipeline latency statistics.
- **Fresh evaluation: 49 synthetic recordings**, seven per language, generated after configuration freeze. Scenarios cover symptoms, medication/dose, allergy/reaction, mixed positive/negative history, uncertain medicine use, vague answers and refusal. WAV hashes/format/reference identity were verified. Two Azure voices per language were used where available.
- These are fictional TTS clips, **not real-speaker or clinical validation**. References/templates are agent-authored; independent fluent-speaker listening and clinical review remain pending. Scenario families overlap regression, and controlled English tests share templates. This is a small development holdout, not a fully independent final test set.
- Reported accuracy is a strict **all-required-facts-per-clip** textual audit, not WER or individual-fact microaccuracy. Conservative medication-spelling failures require fluent review. Every rejection remains in the denominator.
- Malay *petang* and Indonesian *sore* can cover afternoon/evening. Their afternoon outputs fail the canonical evening reference here, but this is partly a reference ambiguity, not established Azure error. Bengali medicine-taking/play verb ambiguity and Malay inhaler wording also require reference review. Removing these concerns would not rescue extraction or latency gates.
- SpeechBrain was tested independently; Whisper received the known language, modelling a confirmed session. The one incorrect LID prediction was not used to route the rest of that clip.
- Prompt, schema, validation and templates were not retuned after fresh outputs. After a client disconnect, only durable checkpoint instrumentation changed; both runtime versions are preserved in the freeze record. The interrupted run's cost is included, but its unsaved outputs are not scored.

## Fresh evaluation results

Counts are correct clips / **7** in every language. `T-ref`: Azure from correct native text. `T-ASR`: Azure from actual Whisper text. `E`: correct-English extraction with frozen validation. `F`: patient-correct translation **and** extraction, valid guard result and correct completeness status.

| Language | LID | Whisper | T-ref | T-ASR | E: 4B | E: 8B | F | Processing median / P95, s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| English | 7 | 6 | 7¹ | 6¹ | 3 | 3 | 3 | 3.75 / 6.26 |
| Mandarin | 7 | 4 | 7 | 5 | 3 | 3 | 3 | 4.00 / 6.66 |
| Malay | 7 | 6 | 5 | 4 | 3 | 3 | 2 | 4.09 / 6.39 |
| Tamil | 7 | 5 | 5 | 4 | 3 | 3 | 2 | 4.77 / 7.79 |
| Bengali | 7 | 2 | 6 | 2 | 3 | 3 | 0 | 5.40 / 8.28 |
| Tagalog | 7 | 7 | 7 | 6 | 3 | 3 | 1 | 4.12 / 6.67 |
| Indonesian | 6 | 7 | 5 | 5 | 3 | 3 | 2 | 4.10 / 6.39 |
| **Total / 49** | **48** | **37** | **42** | **32** | **21** | **21** | **13** | **4.28 / 6.67** |

¹ English bypass, not an Azure translation-quality measurement. Excluding English: T-ref **35/42 (83.3%)**, T-ASR **26/42 (61.9%)**.

LID: **98.0%**; Indonesian medication was predicted Javanese. ASR: **75.5%**. T-ref: **85.7%**; T-ASR: **65.3%**. Validated reference extraction: **42.9%** each. Complete candidate correctness: **26.5%**. These are provisional audit results, not population estimates.

### Clarification and summaries

`G` checks the required clarification/no-clarification decision and target, not independently reviewed fluency. `H-source` checks deterministic rendering of candidate fields or an explicit unresolved message. `H-patient` additionally requires a correct complete pipeline; an unresolved summary is not counted as recovered patient facts.

| Language | G correct / 7 | H-source / 7 | H-patient / 7 |
| --- | --- | --- | --- |
| English | 3 | 7 | 3 |
| Mandarin | 4 | 7 | 3 |
| Malay | 2 | 7 | 2 |
| Tamil | 3 | 7 | 2 |
| Bengali | 2 | 7 | 0 |
| Tagalog | 2 | 7 | 1 |
| Indonesian | 3 | 7 | 2 |
| **Total** | **19/49** | **49/49** | **13/49** |

All **115/115** second clarification attempts generated no further question. Draft wording is development-only. Deterministic summaries added no new content beyond their input fields, but faithfully repeating a corrupted upstream fact is still wrong. Rejected answers produce an unresolved message; full multi-question session summaries were not benchmarked.

## Regression and before/after comparison

Same 66 prior recordings; denominators differ by language. E columns are projected controlled-input results, not separate native-language reasoning tests.

| Language | N | ASR | T-ref | T-ASR | E validated 4B / 8B | F | G | H-source / H-patient |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| English | 12 | 12 | 12 | 12 | 6 / 6 | 7 | 7 | 12 / 7 |
| Mandarin | 12 | 9 | 12 | 10 | 6 / 6 | 6 | 7 | 12 / 6 |
| Malay | 12 | 10 | 11 | 8 | 6 / 6 | 3 | 3 | 12 / 3 |
| Tamil | 12 | 7 | 10 | 5 | 6 / 6 | 2 | 4 | 12 / 2 |
| Bengali | 6 | 3 | 5 | 2 | 3 / 3 | 2 | 3 | 6 / 2 |
| Tagalog | 6 | 6 | 6 | 6 | 3 / 3 | 2 | 2 | 6 / 2 |
| Indonesian | 6 | 6 | 6 | 5 | 3 / 3 | 3 | 3 | 6 / 3 |
| **Total** | **66** | **53** | **62** | **48** | **33 / 33** | **25** | **29** | **66 / 25** |

- On the same 66 transcripts, Azure translation preserved all required facts in **48/66**, versus prior Whisper→Qwen translation **43/66**. Azure still failed 18 clips.
- Prior R2-03B validated pipeline: **27/66**. Revised candidate: **25/66**. Assertion semantics and rejection rules changed, so this is an engineering outcome comparison, not an isolated model-capacity experiment.
- Controlled E had only **21 unique English prompts**, deduplicated across 115 clips. Raw semantic extraction: **4B 11/21**, **8B 10/21**; after frozen validation **both 10/21**. The per-language counts above project those shared outputs; they are not 115 independent inferences. 4B's extra raw pass was rejected for quoting “not provided” as missing-field evidence.
- Original 24-clip translation subset: MERaLiON Q4 **10/24**, prior Whisper→Qwen **17/24**, current Whisper→Azure **19/24**. MERaLiON was not rerun and has no matching fresh-49 result.

## Failures and supported root causes

See [complete expected/actual appendix](R2_03C_FAILURES.md) and hash-bound [semantic review](../../benchmarks/r2_03c/review.json).

| Case | Expected | Actual and consequence |
| --- | --- | --- |
| `c_en_medication` | Atorvastatin **20 mg**, every evening | Whisper: “atavastatin every evening”; loses dose. Candidate asks for dose despite complete spoken reference. |
| `c_bn_symptom` | Left wrist pain; **no cough** | Azure from corrupted ASR: “I started coughing” twice; wrong positive symptom passes source-relative validation as an incomplete candidate. |
| `fresh_ta_negation` | **No** regular medicine; ibuprofen allergy | Translated transcript changes regular-medication polarity; guard accepts the wrong source-relative candidate. |
| `c_tl_allergy` | Amoxicillin causes **itchy** rash | Whisper retains itch; Azure drops it. Evidence isolates this loss to translation. |
| `c_en_negation` | Regular medicines `absent` | Qwen gives `present`, value `none`; literal denial survives, machine state is wrong. Guard rejects. |
| `c_en_uncertainty` | Unknown specific name; known allergy-tablet class | Qwen reports class as `present`; guard expects `unknown` specific name. Schema overload contributes; this is not evidence of an invented named drug. |
| `c_ms_vague` | Capsules; name/dose missing | Qwen treats “a few” as a present dose. Guard rejects. |
| `c_en_declined` | Refusal with null value | Qwen uses literal `declined` as a value. Refusal handling and guard paraphrase coverage fail. |
| `ms_allergy`, `c_tl_symptom` | Valid “rashes”; valid “three days ago” | Narrow regex/substring rules reject correct plural/paraphrase. These count as failures too. |

Across both cohorts, **50/115** candidates pass the experimental guard, but only **38/115** pass the patient-reference pipeline criterion. The other **12** show that evidence validation cannot detect wrong source transcripts, all translation errors or all omissions. **No record was accepted:** every candidate requires confirmation/manual review. Zero accepted inventions is therefore a mechanical hold, not proof of medical safety.

## Measured performance, resources and cost

Fresh serial processing excludes recording/upload, once-per-session language confirmation, reference-only translation, TTS/playback, database/API/UI and durable checkpoint writes. It includes Whisper + actual-text Azure + one extraction + validation/templates. The figures are actual component measurements, not full-system response estimates.

| Fresh component | Median, s | P95, s |
| --- | --- | --- |
| CPU LID, first ≤5 seconds audio | 0.325 | 0.362 |
| Whisper FP16 | 0.674 | 2.007 |
| Azure from ASR, including English bypass | 0.121 | 0.190 |
| Qwen 8B extraction | 3.382 | 5.780 |
| Validation | 0.000226 | 0.000330 |
| Clarification template | 0.000002 | 0.000009 |
| Summary template | 0.000001 | 0.000007 |
| **Processing** | **4.283** | **6.671** |

Cold cached initialization of the test's **SpeechBrain + Whisper + 4B** sequence: **14.276 s**, including Whisper load **3.749 s** and 4B readiness **4.299 s**. Switching to 8B took **6.355 s** while retaining Whisper. **A clean 8B-only container cold start was not separately measured**; adding/subtracting those phases would only be an estimate. First fresh Whisper request: **2.453 s**. Controlled extraction medians: 4B **2.894 s**, 8B **3.675 s**. Qwen generation dominates latency.

One measured container: L4, 4 CPU, 16,384 MiB configured memory. Peak device VRAM **10,226 MiB**; peak summed process-tree RSS **10,459 MiB** (shared pages can be counted twice; not a cgroup physical-RAM reading). During 8B pipeline phases, peak RSS **8,055 MiB**. Sampling interval 0.5 s; short peaks can be missed. CUDA logs show 37/37 8B layers offloaded. Releasing 4B reduced VRAM **9,438 → 3,937 MiB** before loading 8B; Whisper remained loaded. Same-container final probe verified both models resident.

Successful app `ap-bwCNHJMwhxbMcsbO0AiGhx`: **17:18:51–17:32:00 SGT**, stopped. All 12 R2-03C apps, including the interrupted GPU run and failed CPU authentication probes, are stopped with **0 tasks**. Per-case checkpoints are durable in the existing Volume.

Estimated Modal compute **US$0.3625**, using full app lifetimes at L4 $0.74/h + 4 CPU $0.1892/h + 16 GiB $0.128/h, plus CPU preparation/smoke/fixtures. Includes the interrupted run and duplicate 49-clip TTS generation after a lost client response. Completed inference translated **10,956 characters**; two fixture generations requested **5,758 TTS characters**. Earlier smoke/interrupted requests add usage. With **$0.50 Azure/transfer allowance**, **$0.20 contingency** and **$0.4214 for one month of additional 8B storage**, estimated additional total is **US$1.484**, below $2. This is not an invoice; Azure F0 remaining balance was not verified. Credits may reduce charges. Cached weights remain on the Volume; its additional 4.68 GiB continues to accrue storage at about $0.42/month unless removed later. [Modal pricing](https://modal.com/pricing).

## Gates and recommendation

| Gate | Result | Verdict |
| --- | --- | --- |
| Azure authentication / successful requests | All final smoke and benchmark requests succeed | PASS infrastructure |
| Seven-language LID ≥90%, warm ≤2 s | 48/49; P95 0.362 s | PASS synthetic set |
| Medical fact preservation ≥90% | T-ref 85.7%; T-ASR 65.3% | **FAIL** |
| Validated structured extraction ≥90% | Controlled E 42.9%; full pipeline 26.5% | **FAIL** |
| No invented facts in accepted records | 0 accepted; confirmation required for every candidate | PASS hold mechanism; medical safety unproven |
| Warm processing median ≤2.5 s optimisation target | 4.283 s | **FAIL** |
| Earlier median ≤3 / P95 ≤6 s response target | Processing alone 4.283 / 6.671 s | **FAIL** before other system costs |
| Summary computation ≤10 s | Microseconds for per-answer templates | PASS compute; patient accuracy still fails |
| Whisper + Qwen on one L4 | Peak 10,226 MiB VRAM | PASS |
| Additional budget <US$2; GPU shutdown | Estimated $1.484 with reserves; all stopped | PASS estimated budget / observed shutdown |

**Recommendation: do not adopt the revised pipeline or promote 8B based on this run.** Azure improves the old translation subset but does not meet the medical-fact gate. 8B does not improve validated extraction under the tested schema and is slower. Retain reusable infrastructure and deterministic templates as experimental work.

For a separately approved follow-up: first independently review recordings/references; separate known medicine class from unknown specific name and tighten assertion instructions; repair demonstrated validator false rejections and refusal handling using development cases; then freeze and test new unseen recordings. Validate critical medicines/doses/allergies with explicit human confirmation. Do not spend on another quantization/model upgrade until these isolated problems are addressed. **Stop here for owner review.**

Reproduction, exact revisions, licences and portable offline evidence: [R2_03C_SETUP.md](R2_03C_SETUP.md).
