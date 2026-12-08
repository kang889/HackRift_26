"""Offline R2-03C scoring of explicit semantic judgments bound to actual outputs."""

import hashlib
import json
import math
import statistics
from pathlib import Path


def distribution(values):
    values = sorted(values)
    return {
        "n": len(values),
        "median": round(statistics.median(values), 6) if values else None,
        "p95": round(values[math.ceil(len(values) * 0.95) - 1], 6) if values else None,
    }


def calculate(root, review):
    root = Path(root)
    data = (root / "raw-results.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != review["raw_results_sha256"]:
        raise ValueError("Changed actual outputs require a new semantic audit")
    raw = json.loads(data)
    if not raw.get("completed"):
        raise ValueError("Benchmark incomplete; do not mark quality gates passed")
    references = json.loads((root / "all-references.json").read_text(encoding="utf-8"))
    result = {"raw_results_sha256": review["raw_results_sha256"], "cohorts": {}}
    reference_by_case = {"4b": {}, "8b": {}}
    unique = {}
    for model, groups in raw["reference_extraction"].items():
        if set(groups) != set(review["reference_extraction"][model]):
            raise ValueError("Every unique controlled input requires an explicit audit")
        correct = validated = 0
        for key, group in groups.items():
            judgment = review["reference_extraction"][model][key]
            task = group["result"]
            passed = bool(
                judgment["correct"]
                and task.get("http_status") == 200
                and task.get("finish_reason") == "stop"
                and not task.get("thinking_output_present")
            )
            correct += passed
            checked = passed and task["validation"]["valid"]
            validated += checked
            for case_id in group["case_ids"]:
                reference_by_case[model][case_id] = {
                    "semantic": passed,
                    "validated": checked,
                }
        unique[model] = {
            "n": len(groups),
            "correct": correct,
            "validated_correct": validated,
        }
    result["unique_reference_inputs"] = unique
    for cohort, reference_cases in references["cohorts"].items():
        rows = raw["cohorts"][cohort]["cases"]
        by_id = {case["id"]: case for case in reference_cases}
        judgments = review["cohorts"][cohort]
        if (
            len(rows) != len(by_id)
            or {row["id"] for row in rows} != set(by_id)
            or set(judgments) != set(by_id)
        ):
            raise ValueError("Every requested clip must have an explicit audit")
        languages = list(dict.fromkeys(case["language"] for case in reference_cases))
        groups = {}
        for language in [*languages, "all"]:
            subset = [
                row for row in rows if language == "all" or row["language"] == language
            ]
            values = {
                "n": len(subset),
                "asr_correct": 0,
                "azure_reference_correct": 0,
                "azure_transcript_correct": 0,
                "reference_4b_correct": 0,
                "reference_8b_correct": 0,
                "reference_4b_validated": 0,
                "reference_8b_validated": 0,
                "pipeline_correct": 0,
                "raw_extraction_correct": 0,
                "guard_valid": 0,
                "accepted_records": 0,
                "clarification_correct": 0,
                "summary_faithful_to_fields": 0,
                "summary_patient_facts": 0,
                "critical_error_cases": 0,
                "lid_correct": 0,
                "lid_n": 0,
            }
            for row in subset:
                cid = row["id"]
                judgment = judgments[cid]
                for name in (
                    "asr_correct",
                    "azure_reference_correct",
                    "azure_transcript_correct",
                    "raw_extraction_correct",
                    "clarification_correct",
                    "summary_faithful_to_fields",
                ):
                    if type(judgment[name]) is not bool:
                        raise ValueError("Semantic judgments must be explicit booleans")
                values["asr_correct"] += judgment["asr_correct"]
                values["azure_reference_correct"] += judgment["azure_reference_correct"]
                values["azure_transcript_correct"] += judgment[
                    "azure_transcript_correct"
                ]
                values["raw_extraction_correct"] += judgment["raw_extraction_correct"]
                for model in ("4b", "8b"):
                    values[f"reference_{model}_correct"] += reference_by_case[model][
                        cid
                    ]["semantic"]
                    values[f"reference_{model}_validated"] += reference_by_case[model][
                        cid
                    ]["validated"]
                transport = (
                    row["extraction"].get("http_status") == 200
                    and row["extraction"].get("finish_reason") == "stop"
                )
                pipeline = bool(
                    judgment["azure_transcript_correct"]
                    and judgment["raw_extraction_correct"]
                    and row["validation"]["valid"]
                    and transport
                    and row["validation"]["status"] == by_id[cid]["expected_status_c"]
                    and not row["extraction"].get("thinking_output_present")
                )
                values["pipeline_correct"] += pipeline
                values["guard_valid"] += row["validation"]["valid"]
                values["accepted_records"] += row["validation"]["accepted_record"]
                values["clarification_correct"] += judgment["clarification_correct"]
                values["summary_faithful_to_fields"] += judgment[
                    "summary_faithful_to_fields"
                ]
                values["summary_patient_facts"] += bool(
                    pipeline and judgment["summary_faithful_to_fields"]
                )
                values["critical_error_cases"] += bool(judgment.get("critical_errors"))
                if "lid" in row:
                    values["lid_n"] += 1
                    values["lid_correct"] += (
                        row["lid"]["label"].split(":")[0] == row["language"]
                    )
            values["latency"] = {}
            for label, key in (
                ("asr", "asr"),
                ("azure_reference", "azure_reference"),
                ("azure_transcript", "azure_transcript"),
                ("extraction", "extraction"),
                ("clarification", "clarification"),
                ("summary", "summary"),
            ):
                values["latency"][label] = distribution(
                    [
                        row[key]["seconds"]
                        for row in subset
                        if not (key == "asr" and row[key].get("cached_r2_03b"))
                    ]
                )
            values["latency"]["processing"] = distribution(
                [
                    row["processing_seconds"]
                    for row in subset
                    if not row["asr"].get("cached_r2_03b")
                ]
            )
            values["latency"]["lid"] = distribution(
                [row["lid"]["seconds"] for row in subset if "lid" in row]
            )
            values["latency"]["validation"] = distribution(
                [row["validation_seconds"] for row in subset]
            )
            groups[language] = values
        result["cohorts"][cohort] = groups
    result["resources"] = raw["final"]["resources"]
    result["azure_characters"] = sum(
        row[key].get("characters", 0)
        for cohort in raw["cohorts"].values()
        for row in cohort["cases"]
        for key in ("azure_reference", "azure_transcript")
    )
    return result


def md(value):
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def failure_appendix(root, review, destination):
    raw = json.loads((root / "raw-results.json").read_text(encoding="utf-8"))
    refs = json.loads((root / "all-references.json").read_text(encoding="utf-8"))
    lines = [
        "# R2-03C — Expected versus actual failures",
        "",
        "Synthetic, fictional data. Agent textual audit; "
        "no clinical/fluent-speaker validation.",
        "",
    ]
    for model, groups in raw["reference_extraction"].items():
        lines += [f"## {model}: controlled English reference extraction", ""]
        for key, item in groups.items():
            judgment = review["reference_extraction"][model][key]
            if judgment["correct"] and item["result"]["validation"]["valid"]:
                continue
            lines += [
                f"### {key[:12]}",
                "",
                "Correct input: " + md(item["input_en"]),
                "",
                "Actual: " + md(item["result"]["output"]),
                "",
                "Finding: " + md(judgment["notes"]),
                "",
                "Guard: " + md(item["result"]["validation"]["issues"]),
                "",
            ]
    for cohort, result in raw["cohorts"].items():
        references = {case["id"]: case for case in refs["cohorts"][cohort]}
        lines += [f"## {cohort}", ""]
        for row in result["cases"]:
            judgment = review["cohorts"][cohort][row["id"]]
            failed = bool(judgment["notes"] or not row["validation"]["valid"])
            if not failed:
                continue
            ref = references[row["id"]]
            lines += [
                f"### {row['id']}",
                "",
                "Native reference: " + md(ref["utterance"]),
                "",
                "Expected: " + md(ref["expected_answer_en"]),
                "",
                "| Stage | Actual |",
                "| --- | --- |",
                "| Whisper | " + md(row["asr"]["output"]) + " |",
                "| Azure from correct native | "
                + md(row["azure_reference"]["output"])
                + " |",
                "| Azure from Whisper | "
                + md(row["azure_transcript"]["output"])
                + " |",
                "| Extraction | " + md(row["extraction"]["output"]) + " |",
                "| Validation | " + md(row["validation"]["issues"]) + " |",
                "| Clarification | " + md(row["clarification"]) + " |",
                "| Summary | " + md(row["summary"]["text"]) + " |",
                "",
                "Finding: " + md(judgment["notes"]),
                "",
            ]
    destination.write_text("\n".join(lines), encoding="utf-8")


def main():
    backend = Path(__file__).resolve().parents[2]
    root = backend.parent / ".cache/r2-03c"
    if not (root / "raw-results.json").exists():
        # Portable text-only evidence supports offline scoring on a fresh clone.
        root = Path(__file__).with_name("evidence")
    review = json.loads(
        Path(__file__).with_name("review.json").read_text(encoding="utf-8")
    )
    scores = calculate(root, review)
    output = backend.parent / ".cache/r2-03c"
    output.mkdir(parents=True, exist_ok=True)
    (output / "scores.json").write_text(json.dumps(scores, indent=2) + "\n")
    failure_appendix(root, review, backend / "deploy/modal/R2_03C_FAILURES.md")
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
