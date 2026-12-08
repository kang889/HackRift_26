"""Reproducible scoring of an explicit, hash-bound textual audit, entirely offline."""

import hashlib
import json
import math
import statistics
from datetime import datetime
from pathlib import Path

from benchmarks.r2_03.metrics import error_rates

STAGES = ("A", "B", "C", "D", "E", "F", "G_reference", "G")


def distribution(values):
    values = sorted(values)
    if not values:
        return {"n": 0, "median": None, "p95": None}
    return {
        "n": len(values),
        "median": round(statistics.median(values), 4),
        "p95": round(values[math.ceil(0.95 * len(values)) - 1], 4),
    }


def passed(row, stage, judgment, reference):
    task = row[stage]
    transport = task.get("success", task.get("http_status") == 200)
    complete = task.get("finish_reason", "stop") == "stop"
    correct = judgment["stages"][stage] and transport and complete
    if stage == "F":
        correct = (
            correct
            and judgment["stages"]["D"]
            and task["validation"]["accepted"]
            and task["validation"]["status"] == reference["expected_status"]
        )
    if stage in ("G", "G_reference"):
        valid = task["validation"]
        correct = (
            correct
            and valid["accepted"]
            and valid.get("object", {}).get("status") == reference["expected_status"]
        )
    return bool(correct)


def calculate(root, review):
    root = Path(root)
    raw_bytes = (root / "modular-results.json").read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != review["raw_results_sha256"]:
        raise ValueError("Changed outputs require a new textual audit")
    raw = json.loads(raw_bytes)
    refs_bytes = (root / "modular-references.json").read_bytes()
    canonical_refs = refs_bytes.decode("utf-8").replace("\r\n", "\n").encode()
    if hashlib.sha256(canonical_refs).hexdigest() != raw["references_sha256"]:
        raise ValueError("References changed")
    refs = json.loads(refs_bytes)
    scores = {"cohorts": {}, "raw_results_sha256": review["raw_results_sha256"]}
    for cohort, reference_cases in refs["cohorts"].items():
        result = raw["cohorts"][cohort]
        references = {case["id"]: case for case in reference_cases}
        rows = result["cases"]
        judgments = review["cohorts"][cohort]
        if len(rows) != len(references) or set(judgments["cases"]) != set(references):
            raise ValueError("Every requested case must have an explicit audit")
        for row in rows:
            judgment = judgments["cases"][row["id"]]
            if set(judgment["stages"]) != set(STAGES) or not all(
                type(value) is bool for value in judgment["stages"].values()
            ):
                raise ValueError("Each stage needs an explicit boolean judgment")
        groups = {}
        languages = list(dict.fromkeys(case["language"] for case in reference_cases))
        for language in [*languages, "all"]:
            subset = [
                row for row in rows if language == "all" or row["language"] == language
            ]
            cases = [references[row["id"]] for row in subset]
            by_id = {case["id"]: case for case in cases}
            values = {
                "n": len(subset),
                "lid_correct": sum(
                    row["lid"]["label"].split(":")[0] == row["language"]
                    for row in subset
                ),
                "lid_low_confidence": sum(row["lid"]["score"] < 0.75 for row in subset),
                "stages": {},
                "latency": {},
                "evidence_guard_accepted": sum(
                    row["F"]["validation"]["accepted"] for row in subset
                ),
            }
            for stage in STAGES:
                values["stages"][stage] = sum(
                    passed(row, stage, judgments["cases"][row["id"]], by_id[row["id"]])
                    for row in subset
                )
                values["latency"][stage] = distribution(
                    [
                        row[stage]["seconds"]
                        for row in subset
                        if not row[stage].get("first_model_query", False)
                    ]
                )
            values["latency"]["lid"] = distribution(
                [row["lid"]["seconds"] for row in subset]
            )
            for label, field in (
                ("core_sum", "measured_core_component_sum_seconds"),
                (
                    "core_plus_G_sum",
                    "measured_with_clarification_component_sum_seconds",
                ),
            ):
                values["latency"][label] = distribution(
                    [
                        row[field]
                        for row in subset
                        if not row["A"].get("first_model_query", False)
                    ]
                )
            errors = [
                error_rates(by_id[row["id"]]["utterance"], row["A"]["output"])
                for row in subset
            ]
            word_count = sum(item["reference_words"] for item in errors)
            char_count = sum(item["reference_characters"] for item in errors)
            values["asr_wer"] = (
                None
                if language == "zh"
                else sum(item["word_errors"] for item in errors) / word_count
            )
            values["asr_cer"] = (
                sum(item["character_errors"] for item in errors) / char_count
            )
            summaries = [
                item
                for item in result["summaries"]
                if language == "all" or item["language"] == language
            ]
            if any(item["id"] not in judgments["summaries"] for item in summaries):
                raise ValueError("Every summary requires an explicit audit")
            values["H_n"] = len(summaries)
            values["H_correct"] = sum(
                judgments["summaries"][item["id"]]["faithful_to_input"]
                and item.get("http_status") == 200
                and item.get("finish_reason") == "stop"
                for item in summaries
            )
            values["H_patient_truth"] = sum(
                judgments["summaries"][item["id"]]["faithful_to_patient_intent"]
                and item.get("http_status") == 200
                and item.get("finish_reason") == "stop"
                for item in summaries
            )
            values["latency"]["H"] = distribution(
                [item["seconds"] for item in summaries]
            )
            groups[language] = values
        scores["cohorts"][cohort] = groups
    profile = json.loads(
        (root / "modular-resource-profile.json").read_text(encoding="utf-8")
    )
    scores["resources"] = profile["final"]["resources"]
    scores["resource_scope"] = profile["scope"]
    scores["cold_start_seconds"] = raw["cohorts"]["development"]["startup"][
        "total_initialization_seconds"
    ]
    scores["original_final_telemetry_invalid_for_inference"] = (
        raw["final"]["container_identity"]
        != raw["cohorts"]["evaluation"]["container_identity"]
    )
    apps = json.loads((root / "shutdown-report.json").read_text())
    configs = {
        "ap-BiKBuldrZb3PIARYmLBKqH": (0.74, 4, 16),
        "ap-ddU4bqqbX9XpQ43ZJ7vxza": (0.74, 4, 16),
        "ap-GThXydbxzj46MVbFPPLuR1": (0, 2, 4),
        "ap-dg6YY5f5GOIK2BPzhUVLK3": (0, 0.125, 0.25),
        "ap-XHMRYmlDuXTcKghIKEkMru": (0, 0.125, 1),
        # Include superseded crash-loop CPU jobs conservatively, even though they
        # preceded the redirected US$2 additional-budget experiment.
        "ap-v2DWTjfIBjrXFHiY1B5fh4": (0, 2, 4),
        "ap-cqehmDmRdnPGvoCo6eSv0s": (0, 0.125, 0.25),
    }
    costs = []
    for app in apps:
        if app["app_id"] not in configs:
            continue
        if app["state"] != "stopped" or int(app["tasks"]) != 0:
            raise ValueError("An experimental app has not stopped")
        gpu, cpu, memory = configs[app["app_id"]]
        seconds = (
            datetime.fromisoformat(app["stopped_at"])
            - datetime.fromisoformat(app["created_at"])
        ).total_seconds()
        costs.append(
            {
                "app_id": app["app_id"],
                "seconds": seconds,
                "configured_resource_estimate_usd": round(
                    seconds * (gpu + cpu * 0.0473 + memory * 0.008) / 3600, 6
                ),
            }
        )
    scores["compute_estimate_by_app"] = costs
    scores["compute_estimate_usd"] = round(
        sum(c["configured_resource_estimate_usd"] for c in costs), 6
    )
    scores["estimate_with_0_10_usd_reserve"] = round(
        scores["compute_estimate_usd"] + 0.10, 6
    )
    return scores


def escaped(value):
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_failures(root, review, destination):
    raw = json.loads((root / "modular-results.json").read_text(encoding="utf-8"))
    refs = json.loads((root / "modular-references.json").read_text(encoding="utf-8"))
    lines = [
        "# R2-03B expected versus actual failures",
        "",
        "Agent textual audit of synthetic speech; "
        "no independent clinical/fluent review.",
        "All outputs, including passes and evidence quotes, "
        "are retained in the portable evidence JSON.",
        "",
    ]
    for cohort, result in raw["cohorts"].items():
        by_id = {case["id"]: case for case in refs["cohorts"][cohort]}
        lines.extend([f"## {cohort.capitalize()}", ""])
        for row in result["cases"]:
            ref = by_id[row["id"]]
            judged = review["cohorts"][cohort]["cases"][row["id"]]
            failed = [stage for stage in STAGES if not passed(row, stage, judged, ref)]
            if not failed:
                continue
            lines.extend(
                [
                    f"### {row['id']}",
                    "",
                    "Source: " + escaped(ref["utterance"]),
                    "",
                    "Expected: " + escaped(ref["expected_answer_en"]),
                    "",
                    "Expected structured facts: "
                    + escaped(json.dumps(ref["expected_facts"], ensure_ascii=False)),
                    "",
                    f"Expected completeness: `{ref['expected_status']}`.",
                    "",
                    "| Stage | Actual output | Failed check |",
                    "| --- | --- | --- |",
                ]
            )
            for stage in failed:
                notes = judged["failures"].get(
                    stage, "Rejected by protocol/evidence/completeness checks"
                )
                if stage == "F" and not row[stage]["validation"]["accepted"]:
                    notes += "; guard: " + "; ".join(row[stage]["validation"]["errors"])
                lines.append(
                    f"| {stage} | {escaped(row[stage]['output'])} | {escaped(notes)} |"
                )
            lines.append("")
        for item in result["summaries"]:
            judgment = review["cohorts"][cohort]["summaries"][item["id"]]
            if judgment["faithful_to_input"] and judgment["faithful_to_patient_intent"]:
                continue
            lines.extend(
                [
                    f"### H: {item['id']}",
                    "",
                    "Expected patient facts: "
                    + escaped(
                        " ".join(
                            by_id[key]["expected_answer_en"] for key in item["case_ids"]
                        )
                    ),
                    "",
                    "Actual: " + escaped(item["output"]),
                    "",
                    "Finding: " + escaped(judgment["notes"]),
                    "",
                ]
            )
    destination.write_text("\n".join(lines), encoding="utf-8")


def main():
    backend = Path(__file__).resolve().parents[2]
    root = backend.parent / ".cache/r2-03b"
    evidence = Path(__file__).with_name("modular-evidence.json")
    if evidence.exists():
        root.mkdir(parents=True, exist_ok=True)
        package = json.loads(evidence.read_text(encoding="utf-8"))
        for name, item in package["files"].items():
            if Path(name).name != name:
                raise ValueError("Evidence filenames must be local basenames")
            target = root / name
            if not target.exists():
                content = item["text"].encode("utf-8")
                if hashlib.sha256(content).hexdigest() != item["sha256"]:
                    raise ValueError("Portable evidence checksum failed")
                target.write_bytes(content)
    review = json.loads(
        (Path(__file__).with_name("modular-review.json")).read_text(encoding="utf-8")
    )
    scores = calculate(root, review)
    (root / "modular-scores.json").write_text(json.dumps(scores, indent=2) + "\n")
    render_failures(root, review, backend / "deploy/modal/R2_03B_FAILURES.md")
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
