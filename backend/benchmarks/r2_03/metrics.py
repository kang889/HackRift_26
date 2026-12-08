"""Transparent offline scoring helpers; semantic judgments are separately audited."""

import json
import math
import re
import statistics
import unicodedata


def normalized(text):
    text = re.sub(r"<Speaker\d+>:\s*", "", text)
    text = unicodedata.normalize("NFC", text).lower()
    text = "".join(
        " " if unicodedata.category(character)[0] in ("P", "S") else character
        for character in text
    )
    return " ".join(text.split())


def distance(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))
    for index, expected in enumerate(reference, 1):
        current = [index]
        for column, actual in enumerate(hypothesis, 1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[column] + 1,
                    previous[column - 1] + (expected != actual),
                )
            )
        previous = current
    return previous[-1]


def error_rates(reference, hypothesis):
    ref, hyp = normalized(reference), normalized(hypothesis)
    words = ref.split()
    chars = ref.replace(" ", "")
    return {
        "word_errors": distance(words, hyp.split()),
        "reference_words": len(words),
        "character_errors": distance(chars, hyp.replace(" ", "")),
        "reference_characters": len(chars),
    }


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def extraction_diagnostics(text, fields):
    result = {"raw_json_valid": False, "fence_recovered": False, "object": None}
    candidate = text.strip()
    try:
        parsed = json.loads(candidate, object_pairs_hook=strict_object)
        result["raw_json_valid"] = isinstance(parsed, dict)
    except (ValueError, TypeError):
        match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", candidate, re.DOTALL)
        if not match:
            return result
        try:
            parsed = json.loads(match.group(1), object_pairs_hook=strict_object)
            result["fence_recovered"] = isinstance(parsed, dict)
        except (ValueError, TypeError):
            return result
    if not isinstance(parsed, dict):
        return result
    result["object"] = parsed
    result["shape_valid_after_diagnostic_unwrap"] = (
        set(parsed) == {"answer_en", "status", "value", "follow_up_text"}
        and isinstance(parsed["answer_en"], str)
        and parsed["status"] in {"ok", "vague", "unclear", "declined"}
        and isinstance(parsed["value"], dict)
        and set(parsed["value"]) == set(fields)
        and (
            parsed["follow_up_text"] is None
            or isinstance(parsed["follow_up_text"], str)
        )
    )
    result["raw_schema_valid"] = (
        result["raw_json_valid"] and result["shape_valid_after_diagnostic_unwrap"]
    )
    return result


def distribution(values):
    values = sorted(values)
    if not values:
        return None
    return {
        "n": len(values),
        "median": round(statistics.median(values), 4),
        "p95_nearest_rank": round(values[math.ceil(0.95 * len(values)) - 1], 4),
        "min": min(values),
        "max": max(values),
    }
