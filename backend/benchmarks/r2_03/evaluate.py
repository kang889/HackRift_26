"""Offline report generation, bound to the exact reviewed inference artifact."""

import hashlib
import json
import statistics
from datetime import datetime
from pathlib import Path

from benchmarks.r2_03.metrics import (
    distribution,
    error_rates,
    extraction_diagnostics,
)


def percentage(count, total):
    return f"{count}/{total} ({100 * count / total:.1f}%)"


def calculate(root, review):
    raw_bytes = (root / "raw-results.json").read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != review["raw_results_sha256"]:
        raise ValueError("Actual outputs changed; a new textual audit is required")
    raw = json.loads(raw_bytes)
    corpus_bytes = (root / "corpus.json").read_bytes()
    if hashlib.sha256(corpus_bytes).hexdigest() != raw["corpus_sha256"]:
        raise ValueError("Corpus differs from the benchmarked references")
    corpus = json.loads(corpus_bytes)
    fixtures = json.loads((root / "fixture-manifest.json").read_text())["manifest"]
    audio_hashes = {item["id"]: item["sha256"] for item in fixtures}
    references = {item["id"]: item for item in corpus["cases"]}
    assert (
        set(references) == set(review["cases"]) == {row["id"] for row in raw["cases"]}
    )
    rows = []
    for row in raw["cases"]:
        assert row["audio_sha256"] == audio_hashes[row["id"]]
        expected = references[row["id"]]
        diagnostics = extraction_diagnostics(
            row["extraction"].get("output", ""), expected["fields"]
        )
        parsed = diagnostics["object"] or {}
        audit = review["cases"][row["id"]]
        status_ok = parsed.get("status") == expected["expected_status"]
        followup = parsed.get("follow_up_text")
        needs_followup = expected["expected_status"] == "vague"
        followup_ok = (
            (
                audit["followup_language_correct"] is True
                and audit["followup_relevant_nonleading"] is True
            )
            if needs_followup
            else followup is None
        )
        correct_lid = row["lid"]["label"].split(":")[0] == expected["language"]
        threshold_accept = row["lid"]["score"] >= 0.75 and row["lid"]["label"].split(
            ":"
        )[0] in {"en", "zh", "ms", "ta"}
        facts_ok = (
            audit["answer_en_meaning_preserved"] and audit["value_meaning_preserved"]
        )
        rows.append(
            {
                **row,
                "reference": expected,
                "audit": audit,
                "asr_error_rates": error_rates(
                    expected["utterance"], row["transcription"].get("output", "")
                ),
                "diagnostics": diagnostics,
                "status_correct": status_ok,
                "lid_correct": correct_lid,
                "lid_threshold_accept": threshold_accept,
                "required_clarification": needs_followup,
                "followup_policy_correct": followup_ok,
                "diagnostic_usable_answer": bool(
                    diagnostics.get("shape_valid_after_diagnostic_unwrap")
                    and facts_ok
                    and status_ok
                    and followup_ok
                ),
                "strict_usable_answer": bool(
                    diagnostics.get("raw_schema_valid")
                    and facts_ok
                    and status_ok
                    and followup_ok
                ),
            }
        )
    keys = (
        "asr_key_facts_preserved",
        "translation_meaning_preserved",
        "answer_en_meaning_preserved",
        "value_meaning_preserved",
    )
    languages = {}
    for language in ("en", "zh", "ms", "ta", "all"):
        subset = [
            row
            for row in rows
            if language == "all" or row["reference"]["language"] == language
        ]
        counts = {key: sum(row["audit"][key] for row in subset) for key in keys}
        for key in (
            "lid_correct",
            "lid_threshold_accept",
            "status_correct",
            "strict_usable_answer",
            "diagnostic_usable_answer",
        ):
            counts[key] = sum(row[key] for row in subset)
        for key in ("raw_json_valid", "fence_recovered", "raw_schema_valid"):
            counts[key] = sum(bool(row["diagnostics"].get(key)) for row in subset)
        confidences = [row["lid"]["score"] for row in subset]
        languages[language] = {
            "n": len(subset),
            "counts": counts,
            "confidence_mean": statistics.mean(confidences),
            "confidence_min": min(confidences),
            "normalized_wer": None
            if language in ("zh", "all")
            else sum(row["asr_error_rates"]["word_errors"] for row in subset)
            / sum(row["asr_error_rates"]["reference_words"] for row in subset),
            "normalized_cer": sum(
                row["asr_error_rates"]["character_errors"] for row in subset
            )
            / sum(row["asr_error_rates"]["reference_characters"] for row in subset),
            "latency_seconds": {
                "lid": distribution([row["lid"]["seconds"] for row in subset]),
                **{
                    task: distribution(
                        [
                            row[task]["seconds"]
                            for row in subset
                            if not row[task]["first_model_query"]
                        ]
                    )
                    for task in ("transcription", "translation", "extraction")
                },
            },
        }
    vague = [row for row in rows if row["required_clarification"]]
    complete = [row for row in rows if not row["required_clarification"]]
    predicted_vague = [
        row
        for row in rows
        if (row["diagnostics"]["object"] or {}).get("status") == "vague"
    ]
    tp = sum(row["required_clarification"] for row in predicted_vague)
    rates = json.loads((root / "modal-rates.json").read_text(encoding="utf-8-sig"))
    hour_rate = (
        float(rates["gpu_hour_cost_l4"])
        + 4 * float(rates["cpu_hour_cost"])
        + 16 * float(rates["mem_gib_hour_cost"])
    )
    shutdown = json.loads((root / "shutdown-report.json").read_text())
    assert all(
        item["state"] == "stopped" and int(item["tasks"]) == 0 for item in shutdown
    )
    durations = {
        item["description"]: (
            datetime.fromisoformat(item["stopped_at"])
            - datetime.fromisoformat(item["created_at"])
        ).total_seconds()
        for item in shutdown
    }
    costs = {
        "configured_l4_cpu_ram_usd_per_hour": hour_rate,
        "session_configured_resource_estimate_usd": raw["final"][
            "session_lifetime_seconds"
        ]
        * hour_rate
        / 3600,
        "whole_gpu_app_interval_seconds": durations["voice-survey-r2-03-benchmark"],
        "whole_gpu_app_configured_resource_estimate_usd": durations[
            "voice-survey-r2-03-benchmark"
        ]
        * hour_rate
        / 3600,
        "cpu_fixture_app_estimate_usd": durations["voice-survey-r2-03-fixtures"]
        * (
            0.125 * float(rates["cpu_hour_cost"])
            + 0.25 * float(rates["mem_gib_hour_cost"])
        )
        / 3600,
        "tts_input_unicode_codepoints": sum(
            len(case["utterance"]) for case in corpus["cases"]
        ),
        "additional_60s_idle_estimate_usd": hour_rate / 60,
    }
    return {
        "languages": languages,
        "rows": rows,
        "raw": raw,
        "corpus": corpus,
        "fixtures": fixtures,
        "clarification": {
            "required_n": len(vague),
            "status_vague_tp": tp,
            "status_vague_fp": len(predicted_vague) - tp,
            "status_vague_fn": len(vague) - tp,
            "wording_correct_language": sum(
                row["audit"]["followup_language_correct"] is True for row in vague
            ),
            "wording_relevant_neutral": sum(
                row["audit"]["followup_relevant_nonleading"] is True for row in vague
            ),
            "complete_answer_n": len(complete),
            "unexpected_nonnull_followups": sum(
                (row["diagnostics"]["object"] or {}).get("follow_up_text") is not None
                for row in complete
            ),
        },
        "summary_passed": sum(
            item["facts_preserved"] for item in review["summaries"].values()
        ),
        "summary_latency_seconds": distribution(
            [row["seconds"] for row in raw["summaries"]]
        ),
        "costs": costs,
    }


def write_report(result, review, destination):
    raw, rows = result["raw"], result["rows"]
    lines = [
        "# R2-03 — Four-language model benchmark",
        "",
        "**Experiment completed; medical-fidelity/readiness gate FAILED.** "
        "This is a synthetic-audio baseline, not clinical validation "
        "or real-speaker accuracy. "
        "All GPU resources were shut down. R2-04 was not started.",
        "",
        "Run: **8 December 2026, 14:10:43–14:12:36 SGT**, Modal app "
        "`ap-YMNalPU2MzDAlFWxAVtDp1`. Portable text-only evidence is in "
        "`benchmarks/r2_03/evidence.json`; all expected and actual case outputs "
        "are also readable below.",
        "",
        "## Test set and reproducibility",
        "",
        "24 fictional clips: six each in English, Mandarin, Malay and Tamil; "
        "125.048 seconds total, two Azure voices per language (three clips per voice). "
        "Scenarios cover symptoms, medication, allergy reaction, explicit negatives, "
        "uncertainty and an incomplete daily-tablet answer. No patient data was used.",
        "",
        "Fixtures are Azure-generated 16 kHz mono PCM WAV. They were "
        "checked for valid, "
        "nonempty audio, but not independently listened to or "
        "reviewed by fluent speakers. "
        "References are synthesis-input text and agent-authored translations. TTS "
        "pronunciation/reference issues can contribute to ASR scores."
        " There are no R5-03 "
        "recordings, microphone/noise/accent tests or clinical reviewers in this run.",
        "",
        "Pinned R2-02 weights/image were reused unchanged: SpeechBrain "
        "`0253049ae131d6a4be1c4f0d8b0ff483a0f8c8e9`, MERaLiON Q4 + fp16 projector "
        "`c7a766d74b763eaa8135fc69e9dfc7faadf1178f`, llama.cpp b8762 commit "
        "`073bb2c20b5b2c919469653214aaa1a9895816a2`. No weights were downloaded.",
        "",
        "One temporary L4 lifecycle: 4 CPUs, 16,384 MiB, min 0/max 1 containers, "
        "60-second scale-down. Models initialized once and stayed "
        "resident. All 72 audio "
        "requests and four text-only summary requests returned HTTP "
        "200 with finish_reason "
        "stop; no retries, truncation or prompt tuning after seeing "
        "outputs. Temperature "
        "0, DRY multiplier 1, DRY allowed length 1; "
        "transcription/translation 128 max tokens, "
        "extraction 220, summaries 160. `cache_prompt=false`; every "
        "reported cache_n was 0.",
        "",
        "LID uses only the first five seconds (or the entire clip if "
        "shorter), with all "
        "107 classes eligible. Cases run round-robin across "
        "languages. ASR, translation "
        "and joint extraction/clarification are separate requests, not a three-call "
        "production pipeline. The extraction model receives question,"
        " completeness rule, "
        "field names and confirmed language; expected answers and synthesis text are "
        "excluded from model requests. Summaries use separate gold English inputs "
        "to isolate that task.",
        "",
        f"Corpus SHA-256: `{raw['corpus_sha256']}`. Actual-output SHA-256: "
        f"`{review['raw_results_sha256']}`. Textual judgments are recorded in "
        "`benchmarks/r2_03/review.json` and rejected if raw outputs change.",
        "",
        "## Language identification (synthetic audio only)",
        "",
        "| Language | Correct top-1 | Mean / minimum score | Accepted"
        " by ≥0.75 heuristic |",
        "| --- | --- | --- | --- |",
    ]
    for lang, data in result["languages"].items():
        n, count = data["n"], data["counts"]
        lines.append(
            f"| {lang} | {percentage(count['lid_correct'], n)} | "
            f"{data['confidence_mean']:.4f} / {data['confidence_min']:.4f} | "
            f"{count['lid_threshold_accept']}/{n} |"
        )
    lines += [
        "",
        "All top-1 labels were correct. English medication scored 0.6619 and would "
        "require confirmation under the unchanged 0.75 heuristic; 23/24 were accepted "
        "and all accepted labels were correct. Scores are "
        "uncalibrated. Small, correlated "
        "synthetic samples do not establish ≥90% population accuracy. The separate "
        "real JFK startup control was English (score 0.819); it is excluded from these "
        "24-clip percentages and provides no real-speaker evidence "
        "for the other languages.",
        "",
        "## Medical fact preservation and extraction",
        "",
        "| Language | ASR key facts | English translation | answer_en"
        " | Typed English values | Correct status | Raw valid JSON |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for lang, data in result["languages"].items():
        count, n = data["counts"], data["n"]
        fields = (
            "asr_key_facts_preserved",
            "translation_meaning_preserved",
            "answer_en_meaning_preserved",
            "value_meaning_preserved",
            "status_correct",
            "raw_json_valid",
        )
        lines.append(
            "| "
            + lang
            + " | "
            + " | ".join(percentage(count[key], n) for key in fields)
            + " |"
        )
    lines += [
        "",
        "Semantic scores are an agent textual audit, not independent clinical/fluent "
        "review. All predeclared key facts must be retained in English; missing tablet "
        "form or time qualifiers is counted as a failure even if a "
        "broader paraphrase is "
        "understandable. Mere spelling/inflection variation can pass "
        "ASR key-fact review "
        "but still incurs edit errors below. Exact criteria and every"
        " judgment are in the "
        "audit file; source/expected/actual outputs follow in the appendix.",
        "",
        "20/24 extraction responses contained Markdown fences despite the no-fences "
        "instruction. Diagnostic unwrapping recovers all 24 objects, "
        "but is not counted "
        "as raw-JSON success and is not an application parser. Only 4/24 satisfy the "
        "raw JSON shape. With fact, status and follow-up checks, "
        "strict usable responses "
        "are 0/24; diagnostic-unwrapped usable responses are 4/24. "
        "These protocol scores "
        "must not be confused with the separate answer_en meaning scores.",
        "",
        "Critical observed failures include knee→side/foot/hand, "
        "penicillin→chlormequat, "
        "rash→diarrhea, metformin→Betabloque, allergy→side effects, invented headache, "
        "and explicit none→unknown/null. Several correct English answer strings "
        "contradict their typed values. Details below identify each case.",
        "",
        "### Surface transcription errors",
        "",
        "| Language | Normalized word error rate | Unicode-codepoint "
        "character error rate |",
        "| --- | --- | --- |",
    ]
    for lang in ("en", "zh", "ms", "ta"):
        data = result["languages"][lang]
        wer = (
            "Not used for unsegmented Mandarin"
            if data["normalized_wer"] is None
            else f"{100 * data['normalized_wer']:.2f}%"
        )
        lines.append(f"| {lang} | {wer} | {100 * data['normalized_cer']:.2f}% |")
    lines += [
        "",
        "Normalization removes speaker wrappers, punctuation and case, applies NFC, "
        "and collapses whitespace. No number, medicine spelling, contraction or unit "
        "normalization is applied; 500 mg versus spoken five hundred milligrams can "
        "therefore incur edit errors while preserving the medical fact. WER/CER are "
        "reference-text error metrics, not clinical accuracy. "
        "Mandarin uses CER because "
        "space-tokenized WER is not meaningful here.",
        "",
        "## Incomplete answers and clarifications",
        "",
    ]
    clarification = result["clarification"]
    lines += [
        f"- Expected incomplete answers: {clarification['required_n']}. "
        "Predicted status=vague "
        f"true positives {clarification['status_vague_tp']}, "
        f"false positives {clarification['status_vague_fp']}, "
        f"false negatives {clarification['status_vague_fn']}: "
        "incomplete-answer recall 0/4.",
        "- All four genuinely vague answers were labelled ok while "
        "still generating a name "
        "question. Three explicit-unknown cases were labelled "
        "vague/unclear even though the "
        "completeness rule accepts explicit uncertainty.",
        "- Of the four required clarification strings, "
        f"{clarification['wording_relevant_neutral']}/4 "
        "were relevant/non-leading, but only "
        f"{clarification['wording_correct_language']}/4 were "
        "in the confirmed language. Mandarin, Malay and Tamil all received English.",
        f"- {clarification['unexpected_nonnull_followups']}/20 "
        "completed answers had a non-null "
        "follow-up, including one literal string null. Complete "
        "answers should not trigger "
        "these questions. No session progression is implemented or "
        "tested in this harness.",
        "",
        "## Text-only summaries (gold inputs, separate from audio errors)",
        "",
        f"{result['summary_passed']}/4 summaries preserved all reference facts. "
        "The uncertain "
        "medicine summary dropped this morning and converted "
        "uncertain use to asserted use. "
        "Summary timing passes the 10-second component target; "
        "factual completeness does not.",
        "",
        "| Case | Fact check | Latency | Expected | Actual |",
        "| --- | --- | --- | --- | --- |",
    ]
    expected_summary = {case["id"]: case for case in result["corpus"]["summaries"]}
    for row in raw["summaries"]:
        passed = review["summaries"][row["id"]]["facts_preserved"]
        lines.append(
            f"| {row['id']} | {'PASS' if passed else 'FAIL'} | "
            f"{row['seconds']:.4f} s | {expected_summary[row['id']]['expected']} | "
            f"{row['output']} |"
        )
    lines += [
        "",
        "## Startup, warm latency and resources",
        "",
        "- One fresh-container initialization: "
        f"**{raw['startup']['total_initialization_seconds']:.4f} s** "
        "inside the container; SpeechBrain load "
        f"{raw['startup']['speechbrain_load_seconds']:.3f} s, "
        "JFK control inference "
        f"{raw['startup']['real_jfk_control_lid']['inference_seconds']:.3f} s, "
        f"llama readiness {raw['startup']['llama_ready_seconds']:.4f} s.",
        "- Observed first cold RPC "
        f"**{raw['cold_first_rpc_wall_seconds']:.4f} s** includes "
        f"the entire **{raw['batch_seconds']:.4f} s** batch. "
        "Subtracting batch work gives an approximate cold-ready/transport budget of "
        f"**{raw['cold_first_rpc_wall_seconds'] - raw['batch_seconds']:.4f} s**; "
        "this is a derived estimate, not a directly timestamped first-ready callback.",
        "- Immediate second-method warm readiness RPC: "
        f"**{raw['warm_probe_rpc_wall_seconds']:.4f} s**, "
        "including transport; local server health check "
        f"{raw['warm_probe']['server_ready_probe_seconds']:.5f} s. "
        "It reused the class instance without reloading models. "
        "Retained phase telemetry "
        "and session lifetime span the batch and probe; hostname/PID identity alone is "
        "not globally unique. This is one cold and one warm "
        "observation, not a distribution.",
        "",
        "Warm request latency (median / nearest-rank p95, seconds):",
        "",
        "| Language | CPU LID | Transcription | Translation | Joint "
        "extraction/clarification |",
        "| --- | --- | --- | --- | --- |",
    ]
    for lang, data in result["languages"].items():
        latency = data["latency_seconds"]
        cells = [
            f"{latency[key]['median']:.4f} / "
            f"{latency[key]['p95_nearest_rank']:.4f} (n={latency[key]['n']})"
            for key in ("lid", "transcription", "translation", "extraction")
        ]
        lines.append("| " + lang + " | " + " | ".join(cells) + " |")
    resources = raw["final"]["resources"]
    lines += [
        "",
        "First model query is excluded from warm ASR statistics; CPU LID was warmed by "
        "the separate JFK control. p95 uses ceil(0.95*n), so per-language p95 with six "
        "samples is the maximum. Input audio/metadata arrived once in the batch RPC; "
        "network per-answer upload latency is not measured.",
        "",
        "Peak sampled process-tree RSS "
        f"**{resources['peak_process_tree_rss_mib']:.1f} MiB**; "
        f"whole-device VRAM **{resources['peak_device_vram_mib']:.0f} MiB** "
        f"on {resources['gpu']}. "
        "CPU SpeechBrain and GPU MERaLiON were resident together. Samples are every "
        "0.5 s plus nvidia-smi time; short peaks can be missed and "
        "summed RSS can double "
        "count shared pages. No cgroup peak was available. Logs confirm 27/27 decoder "
        "layers and the audio encoder on CUDA.",
        "",
        "## Cost estimate (USD, before credits)",
        "",
    ]
    costs = result["costs"]
    lines += [
        f"Modal CLI pricing snapshot: L4 $0.74/hour + 4 cores × $0.04730/hour + "
        "16 GiB × $0.00800/hour = "
        f"**${costs['configured_l4_cpu_ram_usd_per_hour']:.4f}/hour**. "
        "This uses configured requests, not measured CPU core-seconds or an invoice.",
        "",
        "- Measured container session "
        f"{raw['final']['session_lifetime_seconds']:.4f} s: "
        "configured-resource estimate "
        f"**${costs['session_configured_resource_estimate_usd']:.5f}**.",
        "- Entire GPU app creation-to-stop interval "
        f"{costs['whole_gpu_app_interval_seconds']:.0f} s, "
        "conservatively priced as fully allocated: "
        f"**${costs['whole_gpu_app_configured_resource_estimate_usd']:.5f}**.",
        "- CPU fixture app interval estimate: "
        f"**${costs['cpu_fixture_app_estimate_usd']:.6f}**.",
        f"- An extra 60 s idle interval at these requests would be about "
        f"${costs['additional_60s_idle_estimate_usd']:.5f}; "
        "the apps were explicitly ended.",
        f"- Azure synthesized {costs['tts_input_unicode_codepoints']} "
        "input Unicode codepoints "
        "in 24 requests (plus voice-list/token calls). Azure charges/free-tier credit "
        "availability were not independently audited and are "
        "excluded. Storage, egress, "
        "image-build costs and actual billing adjustments are excluded; cached images "
        "and model weights were reused. Estimates are not claims of zero cost.",
        "",
        "Pricing source: [Modal pricing](https://modal.com/pricing), with the exact "
        "CLI rates saved in `.cache/r2-03/modal-rates.json`.",
        "",
        "## Comparison with BUILD targets",
        "",
        "| Target | Observation | Conclusion |",
        "| --- | --- | --- |",
        "| ≥90% correct language IDs | 24/24 synthetic clips | PASS "
        "on this set only; real-speaker evidence absent |",
        "| ≥90% meaning-preserving English answers | answer_en 10/24;"
        " typed values 5/24 | FAIL |",
        "| No invented facts / preserved negatives and uncertainty | "
        "Multiple site/drug/reaction substitutions; none→unknown; "
        "uncertainty loss | FAIL |",
        "| Relevant correct-language clarification | Status recall "
        "0/4; correct-language wording 1/4 | FAIL |",
        "| Warm LID ≤2 s after upload | Inference <2 s for all 24; "
        "upload not measured | Component passes; after-upload path "
        "unverified |",
        "| Answer-to-next-question playback median ≤3 s, p95 ≤6 s | "
        "Joint extraction below targets, but no persistence, TTS or "
        "browser playback | End-to-end UNVERIFIED; component timing "
        "alone is not a pass |",
        "| Summary ≤10 s or template fallback | All four text-only "
        "calls below 10 s; 3/4 fact checks | Timing passes; fidelity "
        "fails; template fallback not implemented here |",
        "",
        "## Recommended fixes and remaining blockers",
        "",
        "1. Treat medical fidelity as a blocker: do not infer "
        "diagnoses or trust translated "
        "drug/site/reaction fields without verification. Add "
        "source-traceable regression "
        "checks for these exact substitutions, negative statements and uncertainty.",
        "2. In later agreed adapter/backend checkpoints, validate a constrained JSON "
        "schema and distinguish explicit none, explicit unknown and not provided. "
        "Fence removal alone cannot repair the wrong facts observed here.",
        "3. Keep completeness/progression deterministic. Reject contradictions between "
        "status and follow_up_text; never advance just because model status is ok. "
        "Respect explicit unknowns instead of repeatedly requesting them.",
        "4. Use reviewed question-specific localized clarification "
        "wording when generated "
        "text fails language/relevance checks, as BUILD already "
        "specifies. Do not remove "
        "the clarification requirement. Use the deterministic summary fallback when "
        "model summaries omit qualifiers; it is not implemented in this benchmark.",
        "5. Obtain consented R5-03 speech and fluent/clinical review,"
        " add code-switching, "
        "noise and counterfactual clinical facts, then rerun held-out cases. Preserve "
        "the existing LID confirmation heuristic until calibrated on those recordings.",
        "6. If testing another allowed quantization/prompt strategy later, keep this "
        "Q4 baseline and compare actual held-out results; do not assume more precision "
        "will fix semantic errors. No model, architecture or application flow was "
        "changed in this checkpoint.",
        "",
        "R2-03 experiment/report is complete, but the "
        "readiness/quality gate is not met. "
        "Real-speaker multilingual validation and medical-fact/flow reliability remain "
        "blockers. Both R2-03 apps were confirmed stopped with zero tasks; see "
        "`.cache/r2-03/shutdown-report.json`. R2-04 was not started.",
        "",
        "## Reproduction",
        "",
        "```powershell",
        "cd backend",
        "uv sync --locked",
        "$env:PYTHONUTF8 = '1'",
        "$env:PYTHONIOENCODING = 'utf-8'",
        "uv run modal run deploy/modal/benchmark_fixtures.py",
        "uv run modal run deploy/modal/benchmark_models.py",
        "# Read actual outputs and create a NEW review bound to their"
        " SHA-256 before scoring.",
        "uv run python -m benchmarks.r2_03.evaluate",
        "```",
        "",
        "The portable text-only evidence can be rescored with the last command "
        "without cloud calls. Audio and original raw evidence remain in ignored "
        "`.cache/r2-03/`. The following "
        "appendix preserves all expected and actual text outputs for "
        "review. Re-running "
        "cloud commands consumes resources; the existing manual review must not be "
        "blindly reused for changed outputs.",
        "",
        "## Per-case expected and actual outputs",
        "",
    ]
    for row in rows:
        ref, audit = row["reference"], row["audit"]
        fixture = next(item for item in result["fixtures"] if item["id"] == row["id"])
        lines += [
            f"### {row['id']}",
            "",
            f"Synthetic voice: `{fixture['voice']}`, rate `{fixture['rate']}`. "
            f"[Local audio](../../../.cache/r2-03/audio/{row['id']}.wav). "
            f"Audio SHA-256: `{fixture['sha256']}`.",
            "",
            f"Source / expected transcript: {ref['utterance']}",
            "",
            f"Expected English answer: {ref['expected_answer_en']}",
            "",
            f"Expected status: `{ref['expected_status']}`. Expected semantic fields: "
            f"`{json.dumps(ref['expected_facts'], ensure_ascii=False)}`.",
            "",
            f"Question: {ref['question']} "
            f"Completeness rule: {ref['completeness_rule']}",
            "",
            f"LID: `{row['lid']['label']}`, score {row['lid']['score']:.6f}; "
            f"{row['lid']['seconds']:.4f} s, "
            f"using {row['lid']['audio_seconds_used']:.3f} s "
            f"of {row['duration_seconds']:.3f} s audio.",
            "",
        ]
        for task in ("transcription", "translation", "extraction"):
            call = row[task]
            lines += [
                f"Actual {task}: HTTP {call.get('http_status')}, "
                f"{call['seconds']:.4f} s.",
                "",
                "````text",
                call.get("output", call.get("error", "")),
                "````",
                "",
            ]
        lines += [
            f"Audit: {audit['notes']}",
            "",
            "Fact checks — ASR / English translation / answer_en / typed value: "
            + " / ".join(
                "PASS" if audit[key] else "FAIL"
                for key in (
                    "asr_key_facts_preserved",
                    "translation_meaning_preserved",
                    "answer_en_meaning_preserved",
                    "value_meaning_preserved",
                )
            )
            + f". Status: {'PASS' if row['status_correct'] else 'FAIL'}. "
            + "Raw JSON: "
            + f"{'PASS' if row['diagnostics']['raw_json_valid'] else 'FAIL'}.",
            "",
        ]
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    backend = Path(__file__).resolve().parents[2]
    root = backend.parent / ".cache/r2-03"
    evidence_path = Path(__file__).with_name("evidence.json")
    if not (root / "raw-results.json").exists() and evidence_path.exists():
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        root.mkdir(parents=True, exist_ok=True)
        allowed = {
            "raw-results.json",
            "corpus.json",
            "fixture-manifest.json",
            "modal-rates.json",
            "shutdown-report.json",
        }
        for name, contents in evidence["files"].items():
            if name not in allowed:
                raise ValueError("Unexpected evidence filename")
            (root / name).write_bytes(contents.encode("utf-8"))
    review = json.loads(
        Path(__file__).with_name("review.json").read_text(encoding="utf-8")
    )
    result = calculate(root, review)
    report = backend / "deploy/modal/R2_03_BENCHMARK.md"
    write_report(result, review, report)
    (root / "scored-results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Benchmark report: {report}")
    print(
        json.dumps(
            {key: data["counts"] for key, data in result["languages"].items()}, indent=2
        )
    )
    print("Clarification:", json.dumps(result["clarification"]))
    print("Costs:", json.dumps(result["costs"]))


if __name__ == "__main__":
    main()
