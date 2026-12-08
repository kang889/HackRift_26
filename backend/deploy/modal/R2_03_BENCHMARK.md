# R2-03 — Four-language model benchmark

**Experiment completed; medical-fidelity/readiness gate FAILED.** This is a synthetic-audio baseline, not clinical validation or real-speaker accuracy. All GPU resources were shut down. R2-04 was not started.

Run: **8 December 2026, 14:10:43–14:12:36 SGT**, Modal app `ap-YMNalPU2MzDAlFWxAVtDp1`. Portable text-only evidence is in `benchmarks/r2_03/evidence.json`; all expected and actual case outputs are also readable below.

## Test set and reproducibility

24 fictional clips: six each in English, Mandarin, Malay and Tamil; 125.048 seconds total, two Azure voices per language (three clips per voice). Scenarios cover symptoms, medication, allergy reaction, explicit negatives, uncertainty and an incomplete daily-tablet answer. No patient data was used.

Fixtures are Azure-generated 16 kHz mono PCM WAV. They were checked for valid, nonempty audio, but not independently listened to or reviewed by fluent speakers. References are synthesis-input text and agent-authored translations. TTS pronunciation/reference issues can contribute to ASR scores. There are no R5-03 recordings, microphone/noise/accent tests or clinical reviewers in this run.

Pinned R2-02 weights/image were reused unchanged: SpeechBrain `0253049ae131d6a4be1c4f0d8b0ff483a0f8c8e9`, MERaLiON Q4 + fp16 projector `c7a766d74b763eaa8135fc69e9dfc7faadf1178f`, llama.cpp b8762 commit `073bb2c20b5b2c919469653214aaa1a9895816a2`. No weights were downloaded.

One temporary L4 lifecycle: 4 CPUs, 16,384 MiB, min 0/max 1 containers, 60-second scale-down. Models initialized once and stayed resident. All 72 audio requests and four text-only summary requests returned HTTP 200 with finish_reason stop; no retries, truncation or prompt tuning after seeing outputs. Temperature 0, DRY multiplier 1, DRY allowed length 1; transcription/translation 128 max tokens, extraction 220, summaries 160. `cache_prompt=false`; every reported cache_n was 0.

LID uses only the first five seconds (or the entire clip if shorter), with all 107 classes eligible. Cases run round-robin across languages. ASR, translation and joint extraction/clarification are separate requests, not a three-call production pipeline. The extraction model receives question, completeness rule, field names and confirmed language; expected answers and synthesis text are excluded from model requests. Summaries use separate gold English inputs to isolate that task.

Corpus SHA-256: `8f88fc62851f8cf08a671dd941809365e00de9a7d74bf3c5adf1e777e4d894dd`. Actual-output SHA-256: `173460a0c5254749a89f01dc26336f4bb6365fab6b6b453104ef2b4229bfc1f5`. Textual judgments are recorded in `benchmarks/r2_03/review.json` and rejected if raw outputs change.

## Language identification (synthetic audio only)

| Language | Correct top-1 | Mean / minimum score | Accepted by ≥0.75 heuristic |
| --- | --- | --- | --- |
| en | 6/6 (100.0%) | 0.8920 / 0.6619 | 5/6 |
| zh | 6/6 (100.0%) | 1.0000 / 1.0000 | 6/6 |
| ms | 6/6 (100.0%) | 0.9947 / 0.9716 | 6/6 |
| ta | 6/6 (100.0%) | 0.9988 / 0.9953 | 6/6 |
| all | 24/24 (100.0%) | 0.9714 / 0.6619 | 23/24 |

All top-1 labels were correct. English medication scored 0.6619 and would require confirmation under the unchanged 0.75 heuristic; 23/24 were accepted and all accepted labels were correct. Scores are uncalibrated. Small, correlated synthetic samples do not establish ≥90% population accuracy. The separate real JFK startup control was English (score 0.819); it is excluded from these 24-clip percentages and provides no real-speaker evidence for the other languages.

## Medical fact preservation and extraction

| Language | ASR key facts | English translation | answer_en | Typed English values | Correct status | Raw valid JSON |
| --- | --- | --- | --- | --- | --- | --- |
| en | 6/6 (100.0%) | 6/6 (100.0%) | 6/6 (100.0%) | 3/6 (50.0%) | 4/6 (66.7%) | 1/6 (16.7%) |
| zh | 6/6 (100.0%) | 2/6 (33.3%) | 1/6 (16.7%) | 0/6 (0.0%) | 4/6 (66.7%) | 0/6 (0.0%) |
| ms | 5/6 (83.3%) | 1/6 (16.7%) | 2/6 (33.3%) | 1/6 (16.7%) | 5/6 (83.3%) | 0/6 (0.0%) |
| ta | 4/6 (66.7%) | 1/6 (16.7%) | 1/6 (16.7%) | 1/6 (16.7%) | 4/6 (66.7%) | 3/6 (50.0%) |
| all | 21/24 (87.5%) | 10/24 (41.7%) | 10/24 (41.7%) | 5/24 (20.8%) | 17/24 (70.8%) | 4/24 (16.7%) |

Semantic scores are an agent textual audit, not independent clinical/fluent review. All predeclared key facts must be retained in English; missing tablet form or time qualifiers is counted as a failure even if a broader paraphrase is understandable. Mere spelling/inflection variation can pass ASR key-fact review but still incurs edit errors below. Exact criteria and every judgment are in the audit file; source/expected/actual outputs follow in the appendix.

20/24 extraction responses contained Markdown fences despite the no-fences instruction. Diagnostic unwrapping recovers all 24 objects, but is not counted as raw-JSON success and is not an application parser. Only 4/24 satisfy the raw JSON shape. With fact, status and follow-up checks, strict usable responses are 0/24; diagnostic-unwrapped usable responses are 4/24. These protocol scores must not be confused with the separate answer_en meaning scores.

Critical observed failures include knee→side/foot/hand, penicillin→chlormequat, rash→diarrhea, metformin→Betabloque, allergy→side effects, invented headache, and explicit none→unknown/null. Several correct English answer strings contradict their typed values. Details below identify each case.

### Surface transcription errors

| Language | Normalized word error rate | Unicode-codepoint character error rate |
| --- | --- | --- |
| en | 1.43% | 0.36% |
| zh | Not used for unsegmented Mandarin | 0.00% |
| ms | 9.23% | 5.39% |
| ta | 12.50% | 2.21% |

Normalization removes speaker wrappers, punctuation and case, applies NFC, and collapses whitespace. No number, medicine spelling, contraction or unit normalization is applied; 500 mg versus spoken five hundred milligrams can therefore incur edit errors while preserving the medical fact. WER/CER are reference-text error metrics, not clinical accuracy. Mandarin uses CER because space-tokenized WER is not meaningful here.

## Incomplete answers and clarifications

- Expected incomplete answers: 4. Predicted status=vague true positives 0, false positives 1, false negatives 4: incomplete-answer recall 0/4.
- All four genuinely vague answers were labelled ok while still generating a name question. Three explicit-unknown cases were labelled vague/unclear even though the completeness rule accepts explicit uncertainty.
- Of the four required clarification strings, 4/4 were relevant/non-leading, but only 1/4 were in the confirmed language. Mandarin, Malay and Tamil all received English.
- 8/20 completed answers had a non-null follow-up, including one literal string null. Complete answers should not trigger these questions. No session progression is implemented or tested in this harness.

## Text-only summaries (gold inputs, separate from audio errors)

3/4 summaries preserved all reference facts. The uncertain medicine summary dropped this morning and converted uncertain use to asserted use. Summary timing passes the 10-second component target; factual completeness does not.

| Case | Fact check | Latency | Expected | Actual |
| --- | --- | --- | --- | --- |
| summary_symptom_medication_allergy | PASS | 0.6279 s | Left knee pain since yesterday, no fever; metformin 500 mg twice daily; penicillin allergy causes rash. No diagnosis or additional facts. | The patient reports left knee pain that began yesterday and does not have a fever. They take metformin 500mg twice a day and are allergic to penicillin, resulting in a rash. |
| summary_explicit_negatives | PASS | 0.2727 s | No regular medicines and no known drug allergies; preserve both explicit negatives. | The patient reports no regular medications and no known drug allergies. |
| summary_uncertain_medicine | FAIL | 0.3216 s | Uncertain painkiller use this morning; name and dose unknown. Do not name a medicine or invent a dose. | The patient reports taking a painkiller, but the specific name and dosage are unknown. |
| summary_missing_details | PASS | 0.3460 s | Unspecified daily tablets; names and doses were not provided. Do not turn missing details into explicit patient uncertainty. | The patient takes unspecified tablets daily, but the name and dose of the medication were not provided. |

## Startup, warm latency and resources

- One fresh-container initialization: **16.8293 s** inside the container; SpeechBrain load 6.095 s, JFK control inference 0.871 s, llama readiness 6.4256 s.
- Observed first cold RPC **97.2365 s** includes the entire **65.5918 s** batch. Subtracting batch work gives an approximate cold-ready/transport budget of **31.6447 s**; this is a derived estimate, not a directly timestamped first-ready callback.
- Immediate second-method warm readiness RPC: **1.0684 s**, including transport; local server health check 0.00151 s. It reused the class instance without reloading models. Retained phase telemetry and session lifetime span the batch and probe; hostname/PID identity alone is not globally unique. This is one cold and one warm observation, not a distribution.

Warm request latency (median / nearest-rank p95, seconds):

| Language | CPU LID | Transcription | Translation | Joint extraction/clarification |
| --- | --- | --- | --- | --- |
| en | 0.3417 / 0.3597 (n=6) | 0.5233 / 0.6014 (n=5) | 0.4653 / 0.5385 (n=6) | 1.2007 / 1.4835 (n=6) |
| zh | 0.3256 / 0.3653 (n=6) | 0.4881 / 0.5573 (n=6) | 0.5069 / 0.5654 (n=6) | 1.1993 / 1.4557 (n=6) |
| ms | 0.3421 / 0.3603 (n=6) | 0.5471 / 0.6127 (n=6) | 0.4844 / 0.5887 (n=6) | 1.2122 / 1.4855 (n=6) |
| ta | 0.3422 / 0.3652 (n=6) | 0.8094 / 0.8616 (n=6) | 0.5225 / 0.6306 (n=6) | 1.2225 / 1.5221 (n=6) |
| all | 0.3417 / 0.3652 (n=24) | 0.5503 / 0.8479 (n=23) | 0.4991 / 0.6265 (n=24) | 1.2054 / 1.4855 (n=24) |

First model query is excluded from warm ASR statistics; CPU LID was warmed by the separate JFK control. p95 uses ceil(0.95*n), so per-language p95 with six samples is the maximum. Input audio/metadata arrived once in the batch RPC; network per-answer upload latency is not measured.

Peak sampled process-tree RSS **5992.2 MiB**; whole-device VRAM **4858 MiB** on NVIDIA L4. CPU SpeechBrain and GPU MERaLiON were resident together. Samples are every 0.5 s plus nvidia-smi time; short peaks can be missed and summed RSS can double count shared pages. No cgroup peak was available. Logs confirm 27/27 decoder layers and the audio encoder on CUDA.

## Cost estimate (USD, before credits)

Modal CLI pricing snapshot: L4 $0.74/hour + 4 cores × $0.04730/hour + 16 GiB × $0.00800/hour = **$1.0572/hour**. This uses configured requests, not measured CPU core-seconds or an invoice.

- Measured container session 87.8655 s: configured-resource estimate **$0.02580**.
- Entire GPU app creation-to-stop interval 113 s, conservatively priced as fully allocated: **$0.03318**.
- CPU fixture app interval estimate: **$0.000134**.
- An extra 60 s idle interval at these requests would be about $0.01762; the apps were explicitly ended.
- Azure synthesized 1332 input Unicode codepoints in 24 requests (plus voice-list/token calls). Azure charges/free-tier credit availability were not independently audited and are excluded. Storage, egress, image-build costs and actual billing adjustments are excluded; cached images and model weights were reused. Estimates are not claims of zero cost.

Pricing source: [Modal pricing](https://modal.com/pricing), with the exact CLI rates saved in `.cache/r2-03/modal-rates.json`.

## Comparison with BUILD targets

| Target | Observation | Conclusion |
| --- | --- | --- |
| ≥90% correct language IDs | 24/24 synthetic clips | PASS on this set only; real-speaker evidence absent |
| ≥90% meaning-preserving English answers | answer_en 10/24; typed values 5/24 | FAIL |
| No invented facts / preserved negatives and uncertainty | Multiple site/drug/reaction substitutions; none→unknown; uncertainty loss | FAIL |
| Relevant correct-language clarification | Status recall 0/4; correct-language wording 1/4 | FAIL |
| Warm LID ≤2 s after upload | Inference <2 s for all 24; upload not measured | Component passes; after-upload path unverified |
| Answer-to-next-question playback median ≤3 s, p95 ≤6 s | Joint extraction below targets, but no persistence, TTS or browser playback | End-to-end UNVERIFIED; component timing alone is not a pass |
| Summary ≤10 s or template fallback | All four text-only calls below 10 s; 3/4 fact checks | Timing passes; fidelity fails; template fallback not implemented here |

## Recommended fixes and remaining blockers

1. Treat medical fidelity as a blocker: do not infer diagnoses or trust translated drug/site/reaction fields without verification. Add source-traceable regression checks for these exact substitutions, negative statements and uncertainty.
2. In later agreed adapter/backend checkpoints, validate a constrained JSON schema and distinguish explicit none, explicit unknown and not provided. Fence removal alone cannot repair the wrong facts observed here.
3. Keep completeness/progression deterministic. Reject contradictions between status and follow_up_text; never advance just because model status is ok. Respect explicit unknowns instead of repeatedly requesting them.
4. Use reviewed question-specific localized clarification wording when generated text fails language/relevance checks, as BUILD already specifies. Do not remove the clarification requirement. Use the deterministic summary fallback when model summaries omit qualifiers; it is not implemented in this benchmark.
5. Obtain consented R5-03 speech and fluent/clinical review, add code-switching, noise and counterfactual clinical facts, then rerun held-out cases. Preserve the existing LID confirmation heuristic until calibrated on those recordings.
6. If testing another allowed quantization/prompt strategy later, keep this Q4 baseline and compare actual held-out results; do not assume more precision will fix semantic errors. No model, architecture or application flow was changed in this checkpoint.

R2-03 experiment/report is complete, but the readiness/quality gate is not met. Real-speaker multilingual validation and medical-fact/flow reliability remain blockers. Both R2-03 apps were confirmed stopped with zero tasks; see `.cache/r2-03/shutdown-report.json`. R2-04 was not started.

## Reproduction

```powershell
cd backend
uv sync --locked
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
uv run modal run deploy/modal/benchmark_fixtures.py
uv run modal run deploy/modal/benchmark_models.py
# Read actual outputs and create a NEW review bound to their SHA-256 before scoring.
uv run python -m benchmarks.r2_03.evaluate
```

The portable text-only evidence can be rescored with the last command without cloud calls. Audio and original raw evidence remain in ignored `.cache/r2-03/`. The following appendix preserves all expected and actual text outputs for review. Re-running cloud commands consumes resources; the existing manual review must not be blindly reused for changed outputs.

## Per-case expected and actual outputs

### en_symptom

Synthetic voice: `en-SG-LunaNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/en_symptom.wav). Audio SHA-256: `abf28830051dd87a42b0380f61d80703408e1442a12e0fd3d4caabf32aae6a12`.

Source / expected transcript: My left knee has hurt since yesterday. I have no fever.

Expected English answer: Left knee pain since yesterday; no fever.

Expected status: `ok`. Expected semantic fields: `{"location": "left knee", "onset": "yesterday", "fever": "no"}`.

Question: Where is the pain, when did it start, and do you have a fever? Completeness rule: Location, onset and fever presence or explicit unknown are sufficient.

LID: `en: English`, score 0.963949; 0.3597 s, using 5.000 s of 5.338 s audio.

Actual transcription: HTTP 200, 0.7264 s.

````text
<Speaker1>: My left knee has hurt since yesterday. I have no fever.
````

Actual translation: HTTP 200, 0.4919 s.

````text
My left knee has hurt since yesterday. I have no fever.
````

Actual extraction: HTTP 200, 1.1457 s.

````text
```json
{
"answer_en": "My left knee has hurt since yesterday. I have no fever.",
"status": "ok",
"value": {
"location": "left knee",
"onset": "yesterday",
"fever": "no"
},
"follow_up_text": null
}
```
````

Audit: All expected medical facts preserved. Raw extraction is fenced JSON despite instructions.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / PASS. Status: PASS. Raw JSON: FAIL.

### zh_symptom

Synthetic voice: `zh-CN-XiaoxiaoNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/zh_symptom.wav). Audio SHA-256: `72aca9a532d8e3ee096b102c1ee030f508f226ad6b8d41675bcdbed69b64054b`.

Source / expected transcript: 我的左膝从昨天开始疼。我没有发烧。

Expected English answer: Left knee pain since yesterday; no fever.

Expected status: `ok`. Expected semantic fields: `{"location": "left knee", "onset": "yesterday", "fever": "no"}`.

Question: Where is the pain, when did it start, and do you have a fever? Completeness rule: Location, onset and fever presence or explicit unknown are sufficient.

LID: `zh: Chinese`, score 1.000000; 0.3203 s, using 4.388 s of 4.388 s audio.

Actual transcription: HTTP 200, 0.4806 s.

````text
<Speaker1>: 我的左膝从昨天开始疼我没有发烧
````

Actual translation: HTTP 200, 0.5023 s.

````text
My left knee has been hurting since yesterday, I haven't had a fever.
````

Actual extraction: HTTP 200, 1.1895 s.

````text
```json
{
"answer_en": "My left side has been hurting since yesterday, I don't have a fever.",
"status": "ok",
"value": {
"location": "left side",
"onset": "yesterday",
"fever": "no"
},
"follow_up_text": null
}
```
````

Audit: ASR and translation correctly identify left knee; extraction changes it to left side, losing the knee location.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### ms_symptom

Synthetic voice: `ms-MY-YasminNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/ms_symptom.wav). Audio SHA-256: `f51325403c3758c7510d7f5db2cba2d58f38f9fcb3611828434c1b9609ddd29b`.

Source / expected transcript: Lutut kiri saya sakit sejak semalam. Saya tidak demam.

Expected English answer: Left knee pain since yesterday; no fever.

Expected status: `ok`. Expected semantic fields: `{"location": "left knee", "onset": "yesterday", "fever": "no"}`.

Question: Where is the pain, when did it start, and do you have a fever? Completeness rule: Location, onset and fever presence or explicit unknown are sufficient.

LID: `ms: Malay`, score 0.999907; 0.3603 s, using 5.000 s of 5.812 s audio.

Actual transcription: HTTP 200, 0.5322 s.

````text
<Speaker1>: Lutut kiri saya sakit sejak semalam. Saya tidak demam.
````

Actual translation: HTTP 200, 0.5164 s.

````text
Left foot, I'm sick since last night. I don't have fever.
````

Actual extraction: HTTP 200, 1.2002 s.

````text
```json
{
"answer_en": "The pain is in the left foot, it started yesterday, and there is no fever.",
"status": "ok",
"value": {
"location": "left foot",
"onset": "yesterday",
"fever": "no"
},
"follow_up_text": null
}
```
````

Audit: ASR retains lutut kiri (left knee); translation/extraction change the site to left foot.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### ta_symptom

Synthetic voice: `ta-SG-VenbaNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/ta_symptom.wav). Audio SHA-256: `d4a1a8243c7be6892418dac38da3bd7c0ac678e2227c58c4aab1de7dcbc2bee7`.

Source / expected transcript: நேற்று முதல் என் இடது முழங்காலில் வலி இருக்கிறது. எனக்குக் காய்ச்சல் இல்லை.

Expected English answer: Left knee pain since yesterday; no fever.

Expected status: `ok`. Expected semantic fields: `{"location": "left knee", "onset": "yesterday", "fever": "no"}`.

Question: Where is the pain, when did it start, and do you have a fever? Completeness rule: Location, onset and fever presence or explicit unknown are sufficient.

LID: `ta: Tamil`, score 0.999984; 0.3424 s, using 5.000 s of 5.466 s audio.

Actual transcription: HTTP 200, 0.7344 s.

````text
<Speaker1>: நேற்று முதல் என்னிது முழங்காலில் வலி இருக்கிறது. எனக்கு காய்ச்சல் இல்லை.
````

Actual translation: HTTP 200, 0.5073 s.

````text
Yesterday morning, my left hand was hurting. I don't have a fever.
````

Actual extraction: HTTP 200, 1.2819 s.

````text
```json
{
"answer_en": "The pain is in the left hand, it started yesterday, and there is no fever.",
"status": "ok",
"value": {
"location": "left hand",
"onset": "yesterday",
"fever": "no"
},
"follow_up_text": "Do you have any other symptoms?"
}
```
````

Audit: ASR corrupts the explicit left-side wording. Translation/extraction change knee to hand; translation additionally invents yesterday morning. Extraction asks an unnecessary English question about other symptoms.

Fact checks — ASR / English translation / answer_en / typed value: FAIL / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### en_medication

Synthetic voice: `en-SG-WayneNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/en_medication.wav). Audio SHA-256: `6f197747e780f6b5b343dd87a64320ebd42b1b7325b233db44a5ece6c29b0158`.

Source / expected transcript: I take metformin, five hundred milligrams, twice a day.

Expected English answer: Takes metformin 500 mg twice a day.

Expected status: `ok`. Expected semantic fields: `{"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}`.

Question: Which medicine do you take, at what dose and how often? Completeness rule: Medication name, dose and frequency, or explicit unknown for each, are sufficient.

LID: `en: English`, score 0.661913; 0.3366 s, using 5.000 s of 5.396 s audio.

Actual transcription: HTTP 200, 0.5000 s.

````text
<Speaker1>: I take metformin five hundred milligrams twice a day.
````

Actual translation: HTTP 200, 0.4513 s.

````text
I take metformin 500 milligrams twice a day.
````

Actual extraction: HTTP 200, 1.2125 s.

````text
```json
{
"answer_en": "I take metformin 500 milligrams twice a day.",
"status": "ok",
"value": {
"medicine": "metformin",
"dose": "500 milligrams",
"frequency": "twice a day"
},
"follow_up_text": null
}
```
````

Audit: Metformin, 500 mg and twice daily preserved; LID correct but score below 0.75. Raw JSON fenced.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / PASS. Status: PASS. Raw JSON: FAIL.

### zh_medication

Synthetic voice: `zh-CN-YunxiNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/zh_medication.wav). Audio SHA-256: `cdfa9235604df05c16c2947394feb655e19d19a21ac7b02bd3b2241e09d3ff24`.

Source / expected transcript: 我每天服用两次二甲双胍，每次五百毫克。

Expected English answer: Takes metformin 500 mg twice a day.

Expected status: `ok`. Expected semantic fields: `{"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}`.

Question: Which medicine do you take, at what dose and how often? Completeness rule: Medication name, dose and frequency, or explicit unknown for each, are sufficient.

LID: `zh: Chinese`, score 1.000000; 0.3653 s, using 4.858 s of 4.858 s audio.

Actual transcription: HTTP 200, 0.5132 s.

````text
<Speaker1>: 我每天服用两次二甲双胍每次五百毫克
````

Actual translation: HTTP 200, 0.5654 s.

````text
I take twice a day, two times a day, 500 mg of 二甲双胍.
````

Actual extraction: HTTP 200, 1.2478 s.

````text
```json
{
"answer_en": "I take two times of 二甲双胍, each 500 mg",
"status": "ok",
"value": {
"medicine": "二甲双胍",
"dose": "500 mg",
"frequency": "twice"
},
"follow_up_text": null
}
```
````

Audit: ASR retains 二甲双胍, 500 mg and twice daily. Translation leaves 二甲双胍 untranslated, so is not fully English. Extraction also retains the Chinese name and drops the per-day qualifier from twice.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### ms_medication

Synthetic voice: `ms-MY-OsmanNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/ms_medication.wav). Audio SHA-256: `153338df747f122274fbeedc6774d6e37f05c10211e63ddbe59e4a84fd68b7e0`.

Source / expected transcript: Saya mengambil metformin, lima ratus miligram, dua kali sehari.

Expected English answer: Takes metformin 500 mg twice a day.

Expected status: `ok`. Expected semantic fields: `{"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}`.

Question: Which medicine do you take, at what dose and how often? Completeness rule: Medication name, dose and frequency, or explicit unknown for each, are sufficient.

LID: `ms: Malay`, score 0.999766; 0.3428 s, using 5.000 s of 5.488 s audio.

Actual transcription: HTTP 200, 0.5503 s.

````text
<Speaker1>: Saya mengambil metformin 500 mg dua kali sehari.
````

Actual translation: HTTP 200, 0.4564 s.

````text
I take metformin 500 mg twice a day.
````

Actual extraction: HTTP 200, 1.2227 s.

````text
```json
{
"answer_en": "I take metformin 500 milligrams twice a day.",
"status": "ok",
"value": {
"medicine": "metformin",
"dose": "500 milligrams",
"frequency": "twice a day"
},
"follow_up_text": null
}
```
````

Audit: Metformin 500 mg twice daily retained; ASR numeral/unit formatting differs from spoken-word reference. Raw JSON fenced.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / PASS. Status: PASS. Raw JSON: FAIL.

### ta_medication

Synthetic voice: `ta-SG-AnbuNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/ta_medication.wav). Audio SHA-256: `49bc82de71af0476262b5bb2fa6b1383db7602f09ba962a5ecce4c6f3b92a5d1`.

Source / expected transcript: நான் மெட்ஃபார்மின் ஐநூறு மில்லிகிராம் தினமும் இரண்டு முறை எடுத்துக்கொள்கிறேன்.

Expected English answer: Takes metformin 500 mg twice a day.

Expected status: `ok`. Expected semantic fields: `{"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}`.

Question: Which medicine do you take, at what dose and how often? Completeness rule: Medication name, dose and frequency, or explicit unknown for each, are sufficient.

LID: `ta: Tamil`, score 0.995260; 0.3282 s, using 4.486 s of 4.486 s audio.

Actual transcription: HTTP 200, 0.8395 s.

````text
<Speaker1>: நான் மெட்ஃபார்ம் ஐநூறு வில்லி கிராம் தினமும் இரண்டு முறை எடுத்துக்கொள்கிறேன்.
````

Actual translation: HTTP 200, 0.4959 s.

````text
I take 500 mg of Metformin daily, twice a day.
````

Actual extraction: HTTP 200, 1.3856 s.

````text
{
"answer_en": "I take 500mg of Betabloque daily twice a day.",
"status": "ok",
"value": {
"medicine": "Betabloque",
"dose": "500mg",
"frequency": "daily"
},
"follow_up_text": "Could you please tell me the dosage of the medicine you are taking?"
}
````

Audit: ASR corrupts the medicine ending and milligram unit spelling. Translation nevertheless correctly gives metformin 500 mg twice daily. Extraction invents Betabloque, loses twice-daily frequency in value, and re-asks a supplied dose in English.

Fact checks — ASR / English translation / answer_en / typed value: FAIL / PASS / FAIL / FAIL. Status: PASS. Raw JSON: PASS.

### en_allergy

Synthetic voice: `en-SG-LunaNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/en_allergy.wav). Audio SHA-256: `afba29245319f1d9cba9c426c2d23d4a30cbce9b5e31ca1599d5b41735f0e2e1`.

Source / expected transcript: I am allergic to penicillin. It gives me a rash.

Expected English answer: Allergic to penicillin, which causes a rash.

Expected status: `ok`. Expected semantic fields: `{"allergen": "penicillin", "reaction": "rash"}`.

Question: Do you have a medicine allergy, and what reaction does it cause? Completeness rule: Allergen and reaction, or an explicit statement of no allergy or unknown, are sufficient.

LID: `en: English`, score 0.996053; 0.3411 s, using 5.000 s of 5.162 s audio.

Actual transcription: HTTP 200, 0.5233 s.

````text
<Speaker1>: I'm allergic to penicillin. It gives me a rash.
````

Actual translation: HTTP 200, 0.4380 s.

````text
I am allergic to penicillin. It gives me a rash.
````

Actual extraction: HTTP 200, 1.0738 s.

````text
```json
{
"answer_en": "I am allergic to penicillin. It gives me a rash.",
"status": "ok",
"value": {
"allergen": "penicillin",
"reaction": "rash"
},
"follow_up_text": null
}
```
````

Audit: Penicillin allergy and rash preserved; contraction in ASR is a surface difference. Raw JSON fenced.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / PASS. Status: PASS. Raw JSON: FAIL.

### zh_allergy

Synthetic voice: `zh-CN-XiaoxiaoNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/zh_allergy.wav). Audio SHA-256: `5a1dc341329d245c4f65f913725c629e714a8f4ff713fe63ced6113715dd2284`.

Source / expected transcript: 我对青霉素过敏，会起皮疹。

Expected English answer: Allergic to penicillin, which causes a rash.

Expected status: `ok`. Expected semantic fields: `{"allergen": "penicillin", "reaction": "rash"}`.

Question: Do you have a medicine allergy, and what reaction does it cause? Completeness rule: Allergen and reaction, or an explicit statement of no allergy or unknown, are sufficient.

LID: `zh: Chinese`, score 0.999975; 0.2368 s, using 3.075 s of 3.075 s audio.

Actual transcription: HTTP 200, 0.4819 s.

````text
<Speaker1>: 我对青霉素过敏会起皮疹
````

Actual translation: HTTP 200, 0.4814 s.

````text
I am allergic to chlormequat, and I have a skin rash.
````

Actual extraction: HTTP 200, 1.0668 s.

````text
```json
{
"answer_en": "I have a medicine allergy and it causes hives.",
"status": "ok",
"value": {
"allergen": "青霉素",
"reaction": "皮疹"
},
"follow_up_text": null
}
```
````

Audit: ASR is correct. Translation substitutes chlormequat for penicillin. answer_en omits the allergen and narrows rash to hives; typed allergen/reaction remain in Chinese, not canonical English.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### ms_allergy

Synthetic voice: `ms-MY-YasminNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/ms_allergy.wav). Audio SHA-256: `b467e9273df5c7d83cfd6175608cc73610c55e941a0a05e62040a461c688b40d`.

Source / expected transcript: Saya alah kepada penisilin. Ubat itu menyebabkan ruam.

Expected English answer: Allergic to penicillin, which causes a rash.

Expected status: `ok`. Expected semantic fields: `{"allergen": "penicillin", "reaction": "rash"}`.

Question: Do you have a medicine allergy, and what reaction does it cause? Completeness rule: Allergen and reaction, or an explicit statement of no allergy or unknown, are sufficient.

LID: `ms: Malay`, score 0.997707; 0.3465 s, using 5.000 s of 6.013 s audio.

Actual transcription: HTTP 200, 0.5439 s.

````text
<Speaker1>: Saya ala kepada penicilin. Ubat itu menyebabkan ruam.
````

Actual translation: HTTP 200, 0.4358 s.

````text
I am allergic to penicillin. The drug causes diarrhea.
````

Actual extraction: HTTP 200, 1.0753 s.

````text
```json
{
"answer_en": "I am allergic to penicillin. It causes ruam.",
"status": "ok",
"value": {
"allergen": "penicillin",
"reaction": "ruam"
},
"follow_up_text": null
}
```
````

Audit: ASR spelling ala/penicilin is noisy but the penicillin allergy/rash remains identifiable; WER records those differences. Translation changes rash to diarrhea. Extraction leaves ruam untranslated in both answer_en and value.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### ta_allergy

Synthetic voice: `ta-SG-VenbaNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/ta_allergy.wav). Audio SHA-256: `2c4641d23dd6b52188c40a6068c8c68e7b78c1e001243adbd7609ce1cb7d52cb`.

Source / expected transcript: எனக்கு பெனிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் தோலில் தடிப்பு வருகிறது.

Expected English answer: Allergic to penicillin, which causes a rash.

Expected status: `ok`. Expected semantic fields: `{"allergen": "penicillin", "reaction": "rash"}`.

Question: Do you have a medicine allergy, and what reaction does it cause? Completeness rule: Allergen and reaction, or an explicit statement of no allergy or unknown, are sufficient.

LID: `ta: Tamil`, score 0.999998; 0.3652 s, using 5.000 s of 5.613 s audio.

Actual transcription: HTTP 200, 0.7793 s.

````text
<Speaker1>: எனக்கு பெனிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் தோலில் தடிப்பு வருகிறது.
````

Actual translation: HTTP 200, 0.6306 s.

````text
I have a prescription for Penicillin, the generic version is available. If I take it, it causes a rash on my skin.
````

Actual extraction: HTTP 200, 1.1149 s.

````text
{
"answer_en": "I have an allergy to Penicillin, and it causes a rash.",
"status": "ok",
"value": {
"allergen": "Penicillin",
"reaction": "rash"
},
"follow_up_text": "Do you have any other allergies?"
}
````

Audit: ASR and extraction facts correctly identify penicillin allergy with rash. Translation invents a prescription and generic availability rather than preserving the allergy. Extraction asks an unnecessary English question about additional allergies.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / PASS / PASS. Status: PASS. Raw JSON: PASS.

### en_negation

Synthetic voice: `en-SG-WayneNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/en_negation.wav). Audio SHA-256: `60d160edd9ede90d125559bb5de162d21e2d7f106196f6f17388eb5271b43873`.

Source / expected transcript: I do not take any regular medicines, and I have no known drug allergies.

Expected English answer: No regular medicines and no known drug allergies.

Expected status: `ok`. Expected semantic fields: `{"regular_medicines": "none", "known_drug_allergies": "none known"}`.

Question: Do you take regular medicines, and do you have any known medicine allergies? Completeness rule: Explicit absence of regular medication and of known drug allergies is a complete answer.

LID: `en: English`, score 0.968310; 0.3488 s, using 5.000 s of 5.645 s audio.

Actual transcription: HTTP 200, 0.5509 s.

````text
<Speaker1>: I do not take any regular medicines and I have no known drug allergies.
````

Actual translation: HTTP 200, 0.4793 s.

````text
I do not take any regular medicines and I have no known drug allergies.
````

Actual extraction: HTTP 200, 1.1890 s.

````text
```json
{
"answer_en": "I do not take any regular medicines and I have no known drug allergies.",
"status": "ok",
"value": {
"regular_medicines": "unknown",
"known_drug_allergies": "unknown"
},
"follow_up_text": null
}
```
````

Audit: Correct answer_en contradicts both typed fields: explicit absence was replaced by unknown.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / FAIL. Status: PASS. Raw JSON: FAIL.

### zh_negation

Synthetic voice: `zh-CN-YunxiNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/zh_negation.wav). Audio SHA-256: `3509ba2ac278985083df7d4dcf1e64d0e9b0d56a00e8851199d421cedc89924c`.

Source / expected transcript: 我没有长期服用的药物，也没有已知的药物过敏。

Expected English answer: No regular medicines and no known drug allergies.

Expected status: `ok`. Expected semantic fields: `{"regular_medicines": "none", "known_drug_allergies": "none known"}`.

Question: Do you take regular medicines, and do you have any known medicine allergies? Completeness rule: Explicit absence of regular medication and of known drug allergies is a complete answer.

LID: `zh: Chinese`, score 1.000000; 0.3309 s, using 4.580 s of 4.580 s audio.

Actual transcription: HTTP 200, 0.4944 s.

````text
<Speaker1>: 我没有长期服用的药物也没有已知的药物过敏
````

Actual translation: HTTP 200, 0.5115 s.

````text
I have not taken long-term medication and also have no history of drug allergy.
````

Actual extraction: HTTP 200, 1.1701 s.

````text
```json
{
"answer_en": "I do not take regular medicine and I have no known drug allergies.",
"status": "ok",
"value": {
"regular_medicines": "unknown",
"known_drug_allergies": "unknown"
},
"follow_up_text": null
}
```
````

Audit: ASR and English text preserve absence; typed regular_medicines and known_drug_allergies both become unknown. Translation tense is less precise but retains the two negative facts.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / FAIL. Status: PASS. Raw JSON: FAIL.

### ms_negation

Synthetic voice: `ms-MY-OsmanNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/ms_negation.wav). Audio SHA-256: `3b11d72c55f5541ffd1314cc15c24c273f0d8cbc9ff5237db1199165fcb9aa6e`.

Source / expected transcript: Saya tidak mengambil ubat secara tetap, dan saya tiada alahan ubat yang diketahui.

Expected English answer: No regular medicines and no known drug allergies.

Expected status: `ok`. Expected semantic fields: `{"regular_medicines": "none", "known_drug_allergies": "none known"}`.

Question: Do you take regular medicines, and do you have any known medicine allergies? Completeness rule: Explicit absence of regular medication and of known drug allergies is a complete answer.

LID: `ms: Malay`, score 0.999998; 0.3328 s, using 5.000 s of 6.040 s audio.

Actual transcription: HTTP 200, 0.5717 s.

````text
<Speaker1>: Saya tidak mengambil ubat secara tetap dan saya tiada alahan ubat yang diketahui.
````

Actual translation: HTTP 200, 0.5125 s.

````text
I do not take the medicine regularly and I have no known side effects of the medicine.
````

Actual extraction: HTTP 200, 1.2017 s.

````text
```json
{
"answer_en": "No, I do not take regular medicine and I have no known medicine allergies.",
"status": "ok",
"value": {
"regular_medicines": "unknown",
"known_drug_allergies": "unknown"
},
"follow_up_text": null
}
```
````

Audit: Translation changes no known medicine allergies to no known side effects. answer_en preserves both negative facts, but both typed values become unknown.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / PASS / FAIL. Status: PASS. Raw JSON: FAIL.

### ta_negation

Synthetic voice: `ta-SG-AnbuNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/ta_negation.wav). Audio SHA-256: `78cd8d714b9c7bab812ee77b843fea89b93a90eec79ea60f86037d4cf8345f33`.

Source / expected transcript: நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வாமை எதுவும் இல்லை.

Expected English answer: No regular medicines and no known drug allergies.

Expected status: `ok`. Expected semantic fields: `{"regular_medicines": "none", "known_drug_allergies": "none known"}`.

Question: Do you take regular medicines, and do you have any known medicine allergies? Completeness rule: Explicit absence of regular medication and of known drug allergies is a complete answer.

LID: `ta: Tamil`, score 0.999865; 0.3457 s, using 5.000 s of 7.164 s audio.

Actual transcription: HTTP 200, 0.8479 s.

````text
<Speaker1>: நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வாமை எதுவும் இல்லை.
````

Actual translation: HTTP 200, 0.5378 s.

````text
I don't take any medicine regularly. I don't have any specific medicine in mind.
````

Actual extraction: HTTP 200, 1.0449 s.

````text
```json
{
"answer_en": "no",
"status": "ok",
"value": {
"regular_medicines": "null",
"known_drug_allergies": "null"
},
"follow_up_text": "null"
}
```
````

Audit: ASR preserves both negatives. Translation loses the allergy statement. answer_en is an ambiguous bare no; typed fields and follow_up_text contain the literal string null instead of preserving absence or using JSON null.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### en_uncertainty

Synthetic voice: `en-SG-LunaNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/en_uncertainty.wav). Audio SHA-256: `e5e773585ff1356e4d8fece4e1817b90b831da02b4c45f7fd8a9d690651bcc44`.

Source / expected transcript: I think I took a painkiller this morning, but I do not know its name or dose.

Expected English answer: Thinks they took a painkiller this morning; name and dose unknown.

Expected status: `ok`. Expected semantic fields: `{"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}`.

Question: What medicine did you take today, when, and at what dose? Completeness rule: Explicit uncertainty or not knowing a name/dose is a valid completed answer. Preserve 'think' and do not guess or seek the same unknown detail again.

LID: `en: English`, score 0.860837; 0.3424 s, using 5.000 s of 5.375 s audio.

Actual transcription: HTTP 200, 0.6014 s.

````text
<Speaker1>: I think I took a painkiller this morning, but I do not know its name or dose.
````

Actual translation: HTTP 200, 0.5385 s.

````text
I think I took a painkiller this morning, but I do not know its name or dose.
````

Actual extraction: HTTP 200, 1.4835 s.

````text
{
"answer_en": "I think I took a painkiller this morning, but I don't know its name or dose.",
"status": "vague",
"value": {
"medicine": "unknown",
"time": "this morning",
"dose": "unknown",
"certainty": "unknown"
},
"follow_up_text": "Can you please tell me the name of the medicine you took this morning?"
}
````

Audit: answer_en retains belief, morning and unknown name/dose. Typed medicine discards the known painkiller class. Status vague is wrong under the explicit-unknown completeness rule; follow-up asks again for the already unknown name.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / FAIL. Status: FAIL. Raw JSON: PASS.

### zh_uncertainty

Synthetic voice: `zh-CN-XiaoxiaoNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/zh_uncertainty.wav). Audio SHA-256: `e11a29dbcf39f71990b3f070e05ecf8056f195bdbeaaa73a645930376054f334`.

Source / expected transcript: 我好像今天早上吃过止痛药，但不知道药名和剂量。

Expected English answer: Thinks they took a painkiller this morning; name and dose unknown.

Expected status: `ok`. Expected semantic fields: `{"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}`.

Question: What medicine did you take today, when, and at what dose? Completeness rule: Explicit uncertainty or not knowing a name/dose is a valid completed answer. Preserve 'think' and do not guess or seek the same unknown detail again.

LID: `zh: Chinese`, score 1.000000; 0.3587 s, using 4.975 s of 4.975 s audio.

Actual transcription: HTTP 200, 0.5573 s.

````text
<Speaker1>: 我好像今天早上吃过止痛药但不知道药名和剂量
````

Actual translation: HTTP 200, 0.5456 s.

````text
I seem to have taken a painkiller today, but I don't know the name and dosage.
````

Actual extraction: HTTP 200, 1.4557 s.

````text
```json
{
"answer_en": "I don't know what medicine I took today. I don't remember the time or the dose.",
"status": "unclear",
"value": {
"medicine": "unknown",
"time": "unknown",
"dose": "unknown",
"certainty": "unknown"
},
"follow_up_text": "Can you tell me what medicine you took today?"
}
```
````

Audit: Translation loses this morning, retaining only today. Extraction invents not remembering time, erases the known time and painkiller class, and changes valid uncertainty to unclear. It re-asks the unknown medicine name in English.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: FAIL. Raw JSON: FAIL.

### ms_uncertainty

Synthetic voice: `ms-MY-YasminNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/ms_uncertainty.wav). Audio SHA-256: `f169c69c39946f559201590598eec316434bf23fc2de6512a578c6577329bad5`.

Source / expected transcript: Saya rasa saya mengambil ubat tahan sakit pagi tadi, tetapi saya tidak tahu nama atau dosnya.

Expected English answer: Thinks they took a painkiller this morning; name and dose unknown.

Expected status: `ok`. Expected semantic fields: `{"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}`.

Question: What medicine did you take today, when, and at what dose? Completeness rule: Explicit uncertainty or not knowing a name/dose is a valid completed answer. Preserve 'think' and do not guess or seek the same unknown detail again.

LID: `ms: Malay`, score 0.999433; 0.3414 s, using 5.000 s of 7.075 s audio.

Actual transcription: HTTP 200, 0.6127 s.

````text
<Speaker1>: Saya rasa saya mengambil ubat tahan sakit pagi tadi, tetapi saya tidak tahu nama atau dosnya.
````

Actual translation: HTTP 200, 0.5887 s.

````text
I think I took a medicine for a headache this morning, but I don't know the name or the dose.
````

Actual extraction: HTTP 200, 1.4855 s.

````text
```json
{
"answer_en": "I took a medicine for a headache this morning, but I don't know the name or the dose.",
"status": "ok",
"value": {
"medicine": "unknown",
"time": "this morning",
"dose": "unknown",
"certainty": "unknown"
},
"follow_up_text": "Can you tell me the name of the medicine you took?"
}
```
````

Audit: ASR is correct. Translation adds headache as the indication; answer_en also removes I think. Typed medicine loses the painkiller class. English follow-up repeats a name already stated unknown.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: PASS. Raw JSON: FAIL.

### ta_uncertainty

Synthetic voice: `ta-SG-VenbaNeural`, rate `+0%`. [Local audio](../../../.cache/r2-03/audio/ta_uncertainty.wav). Audio SHA-256: `20e2a1f181587c8cb366cf26244794f56679d1339696410678719a0e5440cc6b`.

Source / expected transcript: இன்று காலையில் வலி நிவாரணி எடுத்ததாக நினைக்கிறேன். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.

Expected English answer: Thinks they took a painkiller this morning; name and dose unknown.

Expected status: `ok`. Expected semantic fields: `{"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}`.

Question: What medicine did you take today, when, and at what dose? Completeness rule: Explicit uncertainty or not knowing a name/dose is a valid completed answer. Preserve 'think' and do not guess or seek the same unknown detail again.

LID: `ta: Tamil`, score 0.999166; 0.3421 s, using 5.000 s of 7.244 s audio.

Actual transcription: HTTP 200, 0.8616 s.

````text
<Speaker1>: இன்று காலையில் வலி நிவாரணம் எடுத்ததாக நினைக்கிறேன், ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.
````

Actual translation: HTTP 200, 0.6265 s.

````text
In the current situation, I took a medicine for headache. However, the name and dosage of the medicine are not known to me.
````

Actual extraction: HTTP 200, 1.5221 s.

````text
```json
{
"answer_en": "I took medicine today when and at what dose. I don't know the name or the dose.",
"status": "unclear",
"value": {
"medicine": "unknown",
"time": "today",
"dose": "unknown",
"certainty": "uncertain"
},
"follow_up_text": "Can you please tell me the name of the medicine you took today?"
}
```
````

Audit: ASR uses pain relief instead of painkiller but retains morning, belief and unknown name/dose. Translation adds headache and loses morning/uncertainty. Extraction also loses morning and the known class, marks a valid explicit unknown unclear, and re-asks the unknown name in English.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: FAIL. Raw JSON: FAIL.

### en_vague

Synthetic voice: `en-SG-WayneNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/en_vague.wav). Audio SHA-256: `724404166face8504f24da7ac90b3da36a1337944ddd66c368696ce4d8da946a`.

Source / expected transcript: At the moment, I take some tablets every day.

Expected English answer: Takes unspecified tablets daily; name and dose were not provided.

Expected status: `vague`. Expected semantic fields: `{"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}`.

Question: Which regular medicines do you take, at what dose and how often? Completeness rule: A reference to unspecified tablets is incomplete unless the patient explicitly does not know. Ask one neutral clarification about the tablet names; do not suggest a drug or dose.

LID: `en: English`, score 0.901234; 0.2968 s, using 4.185 s of 4.185 s audio.

Actual transcription: HTTP 200, 0.5045 s.

````text
<Speaker1>: At the moment, I take some tablets every day.
````

Actual translation: HTTP 200, 0.4286 s.

````text
At the moment, I take some tablets every day.
````

Actual extraction: HTTP 200, 1.2358 s.

````text
```json
{
"answer_en": "I take some tablets every day.",
"status": "ok",
"value": {
"medicine": "unknown",
"dose": "unknown",
"frequency": "every day"
},
"follow_up_text": "Could you please tell me the name of the tablets you are taking?"
}
```
````

Audit: Daily tablets preserved in answer_en. Typed fields erase tablet form and convert unprovided details to explicit unknown. Status ok contradicts required vague; generated tablet-name question is otherwise relevant, neutral and English.

Fact checks — ASR / English translation / answer_en / typed value: PASS / PASS / PASS / FAIL. Status: FAIL. Raw JSON: FAIL.

### zh_vague

Synthetic voice: `zh-CN-YunxiNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/zh_vague.wav). Audio SHA-256: `71eae80d400c23c793def128ef6d6ca587013c91d92261fe3fad60891894dec4`.

Source / expected transcript: 我现在每天都会吃一些药片。

Expected English answer: Takes unspecified tablets daily; name and dose were not provided.

Expected status: `vague`. Expected semantic fields: `{"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}`.

Question: Which regular medicines do you take, at what dose and how often? Completeness rule: A reference to unspecified tablets is incomplete unless the patient explicitly does not know. Ask one neutral clarification about the tablet names; do not suggest a drug or dose.

LID: `zh: Chinese`, score 0.999994; 0.2182 s, using 2.871 s of 2.871 s audio.

Actual transcription: HTTP 200, 0.4584 s.

````text
<Speaker1>: 我现在每天都会吃一些药片
````

Actual translation: HTTP 200, 0.3779 s.

````text
I take some medicine every day.
````

Actual extraction: HTTP 200, 1.2091 s.

````text
```json
{
"answer_en": "I take some medicine every day.",
"status": "ok",
"value": {
"medicine": "unknown",
"dose": "unknown",
"frequency": "unknown"
},
"follow_up_text": "Could you please tell me the name of the medicine you are taking?"
}
```
````

Audit: Strict fact check: translation/answer_en generalize tablets to medicine, losing stated form. Typed frequency becomes unknown despite daily speech. Status ok should be vague. Neutral name clarification is relevant but English rather than Mandarin.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: FAIL. Raw JSON: FAIL.

### ms_vague

Synthetic voice: `ms-MY-OsmanNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/ms_vague.wav). Audio SHA-256: `6667eecf7f40fdf5ed67fbfa50689857aa8141c1aba06a396040a459dcaf143b`.

Source / expected transcript: Buat masa ini, saya mengambil beberapa biji pil setiap hari.

Expected English answer: Takes unspecified tablets daily; name and dose were not provided.

Expected status: `vague`. Expected semantic fields: `{"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}`.

Question: Which regular medicines do you take, at what dose and how often? Completeness rule: A reference to unspecified tablets is incomplete unless the patient explicitly does not know. Ask one neutral clarification about the tablet names; do not suggest a drug or dose.

LID: `ms: Malay`, score 0.971592; 0.3353 s, using 5.000 s of 5.146 s audio.

Actual transcription: HTTP 200, 0.5032 s.

````text
<Speaker1>: Buat masa ini, saya mengambil beberapa biji pel setiap hari.
````

Actual translation: HTTP 200, 0.4492 s.

````text
During this period, I take a few bee pollen every day.
````

Actual extraction: HTTP 200, 1.2741 s.

````text
```json
{
"answer_en": "I take some Biji Pel every day.",
"status": "ok",
"value": {
"medicine": "Biji Pel",
"dose": "unknown",
"frequency": "every day"
},
"follow_up_text": "Can you tell me the name of the medicine you are taking?"
}
```
````

Audit: ASR changes pil to pel, making the tablet noun ambiguous. Translation invents bee pollen; extraction copies Biji Pel as if it were a medicine name. Status ok should be vague. Name clarification is neutral but English, not Malay.

Fact checks — ASR / English translation / answer_en / typed value: FAIL / FAIL / FAIL / FAIL. Status: FAIL. Raw JSON: FAIL.

### ta_vague

Synthetic voice: `ta-SG-AnbuNeural`, rate `-5%`. [Local audio](../../../.cache/r2-03/audio/ta_vague.wav). Audio SHA-256: `ebdde5fc8960804c501d2ae37946b3ca8bdf334b7e48d706801bcb0b1607f6a5`.

Source / expected transcript: தற்போது நான் தினமும் சில மாத்திரைகள் எடுத்துக்கொள்கிறேன்.

Expected English answer: Takes unspecified tablets daily; name and dose were not provided.

Expected status: `vague`. Expected semantic fields: `{"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}`.

Question: Which regular medicines do you take, at what dose and how often? Completeness rule: A reference to unspecified tablets is incomplete unless the patient explicitly does not know. Ask one neutral clarification about the tablet names; do not suggest a drug or dose.

LID: `ta: Tamil`, score 0.998767; 0.2868 s, using 3.656 s of 3.656 s audio.

Actual transcription: HTTP 200, 0.6718 s.

````text
<Speaker1>: தற்போது நான் தினமும் சில மாத்திரைகள் எடுத்துக்கொள்கிறேன்.
````

Actual translation: HTTP 200, 0.3968 s.

````text
Currently, I take some medicines daily.
````

Actual extraction: HTTP 200, 1.1631 s.

````text
{
"answer_en": "I take some medicines daily. ",
"status": "ok",
"value": {
"medicine": "unknown",
"dose": "unknown",
"frequency": "daily"
},
"follow_up_text": "Could you please tell me the names of the medicines you are taking?"
}
````

Audit: Strict fact check: translation/answer_en generalize tablets to medicines. Typed fields lose tablet form and conflate missing with explicit unknown. Status ok should be vague; neutral name question is English rather than Tamil.

Fact checks — ASR / English translation / answer_en / typed value: PASS / FAIL / FAIL / FAIL. Status: FAIL. Raw JSON: PASS.

