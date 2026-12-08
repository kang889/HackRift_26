"""Deterministic evidence/shape guards, not proof that a translation is correct."""

import json
import re

from benchmarks.r2_03.metrics import normalized, strict_object

UNKNOWN = re.compile(
    r"\b(unknown|do not know|don t know|does not know|doesn t know|"
    r"cannot remember|can t remember|unsure|not sure)\b"
)
NEGATIVE = re.compile(r"\b(no|not|none|never|without|don t|doesn t)\b")
GENERIC = {
    "a",
    "an",
    "the",
    "some",
    "my",
    "i",
    "take",
    "use",
    "taking",
    "using",
    "medicine",
    "medicines",
    "medication",
    "medications",
    "tablet",
    "tablets",
    "pill",
    "pills",
    "capsule",
    "capsules",
    "inhaler",
    "antibiotic",
    "antibiotics",
    "painkiller",
    "painkillers",
    "pain",
    "reliever",
    "relievers",
    "regular",
    "daily",
    "every",
    "day",
    "morning",
    "each",
    "unspecified",
    "unspecifieds",
}


def validate(output, fields, source):
    errors = []
    try:
        obj = json.loads(output, object_pairs_hook=strict_object)
    except (ValueError, TypeError):
        return {"accepted": False, "errors": ["invalid JSON"], "status": "unclear"}
    if not isinstance(obj, dict) or set(obj) != set(fields):
        return {"accepted": False, "errors": ["wrong fields"], "status": "unclear"}
    source_normal = normalized(source)
    missing = []
    for field, item in obj.items():
        if not isinstance(item, dict) or set(item) != {"state", "value", "evidence"}:
            errors.append(f"{field}: invalid shape")
            continue
        state, value, evidence = item["state"], item["value"], item["evidence"]
        if state not in {"reported", "negative", "unknown", "missing"}:
            errors.append(f"{field}: invalid state")
            continue
        if not isinstance(evidence, str) or not (
            value is None or isinstance(value, str)
        ):
            errors.append(f"{field}: invalid types")
            continue
        quote = normalized(evidence)
        if state == "missing":
            if evidence or value is not None:
                errors.append(
                    f"{field}: missing must have null value and empty evidence"
                )
            missing.append(field)
            continue
        if not quote or quote not in source_normal:
            errors.append(f"{field}: evidence not in source")
        if state == "reported":
            if not value or normalized(value) not in quote:
                errors.append(f"{field}: value not supported verbatim")
            if field == "medicine" and value:
                words = set(normalized(value).split())
                if words and words <= GENERIC:
                    missing.append(field)
        elif state == "negative":
            if value != "none" or not NEGATIVE.search(quote):
                errors.append(f"{field}: unsupported explicit negative")
        elif state == "unknown":
            if not UNKNOWN.search(quote):
                errors.append(f"{field}: unknown lacks explicit evidence")
            if value not in (None, "unknown") and normalized(value) not in quote:
                errors.append(f"{field}: unsupported generic value")
    return {
        "accepted": not errors,
        "errors": errors,
        "fields": obj,
        "status": "unclear" if errors else "vague" if missing else "ok",
        "missing_fields": missing,
    }


def validate_clarification(output):
    try:
        obj = json.loads(output, object_pairs_hook=strict_object)
    except (ValueError, TypeError):
        return {"accepted": False, "reason": "invalid JSON"}
    valid = (
        isinstance(obj, dict)
        and set(obj) == {"status", "follow_up_text"}
        and obj["status"] in {"ok", "vague", "unclear", "declined"}
        and (
            (
                obj["status"] == "vague"
                and isinstance(obj["follow_up_text"], str)
                and bool(obj["follow_up_text"].strip())
                and len(obj["follow_up_text"]) <= 240
            )
            or (obj["status"] != "vague" and obj["follow_up_text"] is None)
        )
    )
    return {"accepted": valid, "object": obj}
