"""Offline threshold recommendations from reviewed, speaker-separated feedback.

Run: python -m app.language_calibration feedback.json
No recordings, model loading, network, training or automatic policy activation.
"""

import argparse
import json
import math
from pathlib import Path

from app.language_id import SUPPORTED_LANGUAGES
from app.language_policy import LanguagePolicy


def validate_feedback(records, min_per_language):
    if not records or min_per_language < 1:
        raise ValueError("Reviewed development and evaluation feedback required")
    speakers = {"development": set(), "evaluation": set()}
    counts = {split: dict.fromkeys(SUPPORTED_LANGUAGES, 0) for split in speakers}
    revisions = set()
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("Each feedback record must be an object")
        if (
            row.get("detector_version") != "r2v2"
            or not isinstance(row.get("model_revision"), str)
            or not row["model_revision"].strip()
        ):
            raise ValueError(
                "Feedback must identify this detector and pinned model revision"
            )
        revisions.add(row["model_revision"])
        split = row.get("split")
        expected = row.get("expected_language")
        if row.get("reviewed") is not True or split not in speakers:
            raise ValueError("Feedback must be reviewed with an explicit split")
        if expected not in (*SUPPORTED_LANGUAGES, "other"):
            raise ValueError("Invalid feedback language")
        if not isinstance(row.get("predicted_language"), str):
            raise ValueError(
                "Predicted language required, including unsupported labels"
            )
        speaker = row.get("speaker_id")
        if not isinstance(speaker, str) or not speaker.strip():
            raise ValueError("Pseudonymous speaker ID required for held-out evaluation")
        speakers[split].add(speaker)
        for key in ("score", "speech_seconds"):
            value = row.get(key)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError("Finite score and speech duration required")
        if not 0 <= row["score"] <= 1 or not 0.6 <= row["speech_seconds"] <= 5:
            raise ValueError("Feedback score or duration out of bounds")
        runner = row.get("runner_up_score")
        if (
            isinstance(runner, bool)
            or not isinstance(runner, (int, float))
            or not math.isfinite(runner)
            or not 0 <= runner <= row["score"]
        ):
            raise ValueError("Valid top-two scores required for calibration")
        if expected in SUPPORTED_LANGUAGES:
            counts[split][expected] += 1
    if speakers["development"] & speakers["evaluation"]:
        raise ValueError("Evaluation speakers must be unseen during development")
    if len(revisions) != 1:
        raise ValueError("Do not mix model revisions in one calibration run")
    if any(
        count < min_per_language
        for languages in counts.values()
        for count in languages.values()
    ):
        raise ValueError("Insufficient reviewed feedback per language in each split")


def evaluate(records, policy):
    def metrics(rows):
        accepted = [
            r
            for r in rows
            if r["predicted_language"] in SUPPORTED_LANGUAGES
            and policy.accepts(r["score"], r["runner_up_score"], r["speech_seconds"])
        ]
        correct = sum(
            r["predicted_language"] == r["expected_language"] for r in accepted
        )
        return {
            "raw_accuracy": sum(
                r["predicted_language"] == r["expected_language"] for r in rows
            )
            / len(rows)
            if rows
            else None,
            "samples": len(rows),
            "suggested": len(accepted),
            "correct_suggestions": correct,
            "wrong_suggestions": len(accepted) - correct,
            "suggestion_accuracy": correct / len(accepted) if accepted else None,
            "coverage": len(accepted) / len(rows) if rows else 0,
        }

    return {
        **metrics(records),
        "per_language": {
            code: metrics([r for r in records if r["expected_language"] == code])
            for code in (*SUPPORTED_LANGUAGES, "other")
        },
    }


def _passes(report, target):
    # Refusing every sample cannot pass a quality gate. Report coverage alongside
    # accuracy; a higher threshold has not changed the model's raw predictions.
    return (
        all(
            report["per_language"][code]["suggested"] > 0
            and report["per_language"][code]["suggestion_accuracy"] >= target
            for code in SUPPORTED_LANGUAGES
        )
        and report["wrong_suggestions"] <= (1 - target + 1e-9) * report["suggested"]
    )


def recommend(records, *, min_per_language=10, target=0.9):
    if not 0 < target <= 1:
        raise ValueError("Accuracy target must be between zero and one")
    validate_feedback(records, min_per_language)
    dev = [r for r in records if r["split"] == "development"]
    evaluation = [r for r in records if r["split"] == "evaluation"]
    baseline = LanguagePolicy()
    best, best_coverage = None, -1
    for threshold in (0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95):
        for short_threshold in (0.75, 0.8, 0.85, 0.9, 0.95):
            if short_threshold < threshold:
                continue
            for margin in (0.15, 0.2, 0.3):
                policy = LanguagePolicy(
                    threshold, margin, short_threshold, max(margin, 0.2)
                )
                report = evaluate(dev, policy)
                if _passes(report, target) and report["coverage"] > best_coverage:
                    best, best_coverage = policy, report["coverage"]
    result = {
        "status": "NO_VALID_CANDIDATE",
        "target": target,
        "baseline_evaluation": evaluate(evaluation, baseline),
        "candidate": None,
        "note": (
            "Scores are uncalibrated. This only tunes suggestion/fallback gates, "
            "not model weights. No policy was activated."
        ),
    }
    if best:
        held_out = evaluate(evaluation, best)
        result.update(
            status="PASS" if _passes(held_out, target) else "FAIL",
            candidate=best.document(),
            development=evaluate(dev, best),
            evaluation=held_out,
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feedback", type=Path)
    args = parser.parse_args()
    try:
        records = json.loads(args.feedback.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError("Feedback JSON must be an array")
        result = recommend(records)
    except (OSError, ValueError, TypeError, KeyError):
        # Do not echo source data or file contents to logs.
        parser.exit(
            2,
            "Invalid feedback: use reviewed, speaker-separated records for "
            "all seven languages (10 per language per split).\n",
        )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
