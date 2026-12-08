"""Print selected evidence for an explicit textual audit; never auto-claim accuracy."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohort", default="evaluation")
    parser.add_argument("--language")
    parser.add_argument("--stages", default="A,B,C,D,E,F,G_reference,G")
    args = parser.parse_args()
    root = Path.cwd().parent / ".cache/r2-03b"
    results = json.loads((root / "modular-results.json").read_text(encoding="utf-8"))
    references = json.loads(
        (root / "modular-references.json").read_text(encoding="utf-8")
    )
    by_id = {case["id"]: case for case in references["cohorts"][args.cohort]}
    for row in results["cohorts"][args.cohort]["cases"]:
        if args.language and row["language"] != args.language:
            continue
        ref = by_id[row["id"]]
        print("\nCASE", row["id"], "LID", row["lid"])
        print("SOURCE", ref["utterance"])
        print(
            "EXPECTED",
            ref["expected_answer_en"],
            ref["expected_facts"],
            ref["expected_status"],
        )
        for stage in args.stages.split(","):
            print(stage, row[stage].get("output"))
            if "validation" in row[stage]:
                print("GUARD", json.dumps(row[stage]["validation"], ensure_ascii=False))


if __name__ == "__main__":
    main()
