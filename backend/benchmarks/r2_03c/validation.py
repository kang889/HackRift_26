"""Experimental role/assertion guards; source truth still requires human review."""

import json
import re
import unicodedata

from benchmarks.r2_03.metrics import strict_object
from benchmarks.r2_03c.numbers import measurements, numeral_text
from benchmarks.r2_03c.schema import ASSERTIONS

CONTRACTIONS = {
    "can't": "cannot",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "haven't": "have not",
    "hasn't": "has not",
    "isn't": "is not",
    "wasn't": "was not",
    "weren't": "were not",
    "won't": "will not",
    "i'm": "i am",
    "i've": "i have",
}
TOPICS = {
    "medicine": r"\b(name|medicine|medication|drug|tablet|capsule|pill|inhaler)\b",
    "regular_medicines": r"\b(medicine|medicines|medication|medications|drug|drugs)\b",
    "dose": r"\b(dose|dosage|strength|amount|quantity)\b",
    "frequency": (
        r"\b(how often|frequency|times|daily|every|each|morning|evening|night)\b"
    ),
    "allergen": r"\b(allerg\w*|reaction)\b",
    "known_drug_allergies": r"\b(allerg\w*)\b",
    "reaction": r"\b(reaction|rash|swell\w*|itch\w*|wheez\w*|hives)\b",
    "fever": r"\b(fever|temperature|febrile)\b",
    "cough": r"\bcough\w*\b",
    "dizziness": r"\b(dizz\w*|lightheaded\w*)\b",
    "certainty": (
        r"\b(think|thinks|might|may|seem\w*|uncertain|unsure|possible|possibly|perhaps)\b"
    ),
    "time": r"\b(morning|evening|night|today|yesterday|ago|last|this|am|pm)\b",
    "onset": (
        r"\b(morning|evening|night|today|yesterday|ago|last|this|day|days|since)\b"
    ),
    "location": (
        r"\b(knee|ankle|wrist|hand|foot|leg|arm|head|chest|abdomen|back|"
        r"shoulder|hip|side|stomach)\b"
    ),
}
UNKNOWN = re.compile(
    r"\b(unknown|do not know|does not know|cannot remember|not sure|unsure|"
    r"do not remember)\b"
)
DECLINE = re.compile(
    r"\b(prefer not|do not want|refuse|decline|rather not|will not discuss)\b"
)
HEDGE = re.compile(
    r"\b(think|thinks|might|may have|seem\w*|uncertain|possibly|perhaps|not certain)\b"
)
FREQUENCY = re.compile(
    r"\b(once|twice|daily|nightly|every|each|per day|a day|times|as needed|"
    r"morning|evening|night)\b"
)
GENERIC = set(
    (
        "a an some several unspecified medicine medicines medication medications "
        "drug drugs tablet tablets capsule capsules pill pills inhaler painkiller "
        "painkillers antibiotic antibiotics antihistamine antihistamines pain "
        "relief reliever allergy for the my device"
    ).split()
)


def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    for original, replacement in CONTRACTIONS.items():
        text = text.replace(original, replacement)
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def generic_medicine(value):
    words = set(normalized(value or "").split())
    return bool(words) and words <= GENERIC


def clauses(text):
    return re.split(
        r"[.;]|\bbut\b|\bhowever\b|\band\s+(?=(?:i|they|we|he|she|have|has|no)\b)",
        text.lower(),
    )


def unknown_supported(text, field):
    norm = normalized(text)
    if field in {"allergen", "known_drug_allergies"} and re.search(
        r"\bdo not know of any\b|\bnot aware of any\b", norm
    ):
        return False
    topic = TOPICS.get(field, re.escape(field.replace("_", " ")))
    return any(
        UNKNOWN.search(normalized(clause)) and re.search(topic, normalized(clause))
        for clause in clauses(text)
    )


def absence_supported(text, field):
    topic = TOPICS.get(field, re.escape(field.replace("_", " ")))
    for clause in clauses(text):
        norm = normalized(clause)
        if not re.search(topic, norm):
            continue
        if field in {"allergen", "known_drug_allergies"} and re.search(
            r"\bdo not know of any\b|\bnot aware of any\b", norm
        ):
            return True
        if UNKNOWN.search(norm) or re.search(
            r"\bnot provided|not specified|not reported|not given\b", norm
        ):
            continue
        if re.search(r"\b(no|not|none|never|without)\b", norm):
            return True
    return False


def frequency_count(text):
    norm = numeral_text(normalized(text))
    if "twice" in norm:
        return 2
    if "once" in norm:
        return 1
    match = re.search(r"\b(\d+) times\b", norm)
    return int(match[1]) if match else None


def validate(output, required, source, confirmed=False):
    issues = []
    try:
        obj = json.loads(output, object_pairs_hook=strict_object)
        fields, uncertainty = obj["fields"], obj["uncertainty"]
    except (ValueError, TypeError, KeyError):
        return {
            "valid": False,
            "issues": ["invalid JSON/root shape"],
            "status": "unresolved",
            "accepted_record": False,
            "requires_confirmation": True,
        }
    if (
        set(obj) != {"fields", "uncertainty"}
        or not isinstance(fields, dict)
        or set(fields) != set(required)
    ):
        return {
            "valid": False,
            "issues": ["wrong required fields"],
            "status": "unresolved",
            "accepted_record": False,
            "requires_confirmation": True,
        }
    source_norm = normalized(source)
    missing, declined = [], []
    for field, item in fields.items():
        if not isinstance(item, dict) or set(item) != {
            "value",
            "evidence",
            "assertion",
        }:
            issues.append(f"{field}: wrong shape")
            continue
        value, evidence, assertion = item["value"], item["evidence"], item["assertion"]
        if (
            assertion not in ASSERTIONS
            or not isinstance(evidence, str)
            or not (value is None or isinstance(value, str))
        ):
            issues.append(f"{field}: wrong types/assertion")
            continue
        quote = normalized(evidence)
        if evidence and (not quote or quote not in source_norm):
            issues.append(f"{field}: evidence not in source")
        if value and normalized(value) not in quote:
            # Only equivalent written/numeric measurement notation may differ.
            if (
                field != "dose"
                or not measurements(value)
                or not set(measurements(value)) <= set(measurements(evidence))
            ):
                issues.append(f"{field}: value not supported by evidence")
        if assertion == "insufficient_detail":
            missing.append(field)
            if value is not None and not (
                field == "medicine" and generic_medicine(value)
            ):
                issues.append(
                    f"{field}: incomplete value must be null or a generic medicine"
                )
            if value is None and evidence:
                issues.append(f"{field}: missing value must use empty evidence")
        elif not quote:
            issues.append(f"{field}: assertion has no evidence")
        elif assertion == "absent":
            if value is not None or not absence_supported(evidence, field):
                issues.append(f"{field}: unsupported absence/unknown confusion")
        elif assertion == "unknown":
            if not unknown_supported(evidence, field):
                issues.append(f"{field}: no explicit field-specific unknown")
            if value is not None and not (
                field == "medicine" and generic_medicine(value)
            ):
                issues.append(
                    f"{field}: explicit unknown cannot assert a specific value"
                )
        elif assertion == "declined":
            declined.append(field)
            if value is not None or not DECLINE.search(normalized(evidence)):
                issues.append(f"{field}: refusal not explicit")
        elif assertion == "present":
            if not value:
                issues.append(f"{field}: present requires a value")
            if field in {
                "fever",
                "cough",
                "dizziness",
                "regular_medicines",
                "allergen",
                "known_drug_allergies",
            } and absence_supported(evidence, field):
                issues.append(f"{field}: present conflicts with explicit absence")
            if unknown_supported(source, field) and field in {
                "medicine",
                "dose",
                "known_drug_allergies",
            }:
                issues.append(f"{field}: present conflicts with explicit unknown")
            if field == "dose":
                amounts = measurements(value or "")
                if not amounts or not set(amounts) <= set(measurements(evidence)):
                    issues.append(
                        "dose: requires supported numeric amount and unit, "
                        "not frequency"
                    )
                if FREQUENCY.search(normalized(value or "")):
                    issues.append("dose: contains a frequency")
            elif field == "frequency":
                if not FREQUENCY.search(normalized(value or "")):
                    issues.append("frequency: missing frequency expression")
                expected_count = frequency_count(source)
                if (
                    expected_count is not None
                    and frequency_count(value or "") != expected_count
                ):
                    issues.append("frequency: changed or omitted numeric count")
                for period in ("morning", "evening", "night"):
                    if re.search(
                        rf"\b(every|each) {period}\b", source_norm
                    ) and period not in normalized(value or ""):
                        issues.append(f"frequency: lost {period} qualifier")
            elif field in {
                "location",
                "time",
                "onset",
                "certainty",
                "allergen",
                "known_drug_allergies",
                "reaction",
                "fever",
                "cough",
                "dizziness",
            }:
                topic = TOPICS[field]
                if not re.search(topic, normalized(evidence)):
                    issues.append(f"{field}: evidence lacks field context")
            if field == "medicine" and generic_medicine(value):
                missing.append(field)
    if (
        not isinstance(uncertainty, dict)
        or set(uncertainty) != {"explicit", "evidence"}
        or type(uncertainty.get("explicit")) is not bool
        or not isinstance(uncertainty.get("evidence"), str)
    ):
        issues.append("uncertainty: invalid shape")
    else:
        hedge = normalized(uncertainty["evidence"])
        if uncertainty["explicit"]:
            if not hedge or hedge not in source_norm or not HEDGE.search(hedge):
                issues.append("uncertainty: unsupported hedge")
        elif uncertainty["evidence"] or HEDGE.search(source_norm):
            issues.append("uncertainty: lost explicit hedge")
    status = (
        "unresolved"
        if issues
        else "declined"
        if declined
        else "insufficient_detail"
        if missing
        else "complete"
    )
    # This experiment has no confirmation UI. A valid extraction is a candidate,
    # never a clinically accepted record without an explicit confirmation signal.
    return {
        "valid": not issues,
        "issues": issues,
        "fields": fields,
        "uncertainty": uncertainty,
        "status": status,
        "missing_fields": list(dict.fromkeys(missing)),
        "requires_confirmation": True,
        "accepted_record": bool(confirmed and not issues and status == "complete"),
    }
