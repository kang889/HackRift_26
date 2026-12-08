"""Internal experimental extraction schema, separate from shared API contracts."""

import json

ASSERTIONS = ["present", "absent", "unknown", "declined", "insufficient_detail"]
SAMPLING = {
    "temperature": 0,
    "top_p": 0.8,
    "top_k": 20,
    "min_p": 0,
    "seed": 42,
    "cache_prompt": False,
    "chat_template_kwargs": {"enable_thinking": False},
}


def extraction_schema(fields):
    item = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "value": {"type": ["string", "null"]},
            "evidence": {"type": "string"},
            "assertion": {"type": "string", "enum": ASSERTIONS},
        },
        "required": ["value", "evidence", "assertion"],
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "fields": {
                "type": "object",
                "additionalProperties": False,
                "properties": {field: item for field in fields},
                "required": fields,
            },
            "uncertainty": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "explicit": {"type": "boolean"},
                    "evidence": {"type": "string"},
                },
                "required": ["explicit", "evidence"],
            },
        },
        "required": ["fields", "uncertainty"],
    }


def extraction_prompt(text, case):
    return (
        "Extract the fictional patient's English answer into the supplied JSON schema. "
        "Use only the answer, never facts suggested by the question. Do not diagnose "
        "or guess. Each field needs a short value, an exact verbatim source evidence "
        "span and an assertion. present=explicitly reported; absent=explicit denial; "
        "unknown=patient explicitly does not know/cannot remember; declined=explicit "
        "refusal; insufficient_detail=not provided or only a generic description. "
        "For absent/declined use value=null. For unknown use value=null EXCEPT retain "
        "an explicitly stated generic medicine class (e.g. painkiller), while its "
        "specific name remains unknown. Evidence must support BOTH value and "
        "assertion; "
        "use a longer exact span if needed. For missing information use "
        "insufficient_detail, value=null, evidence=''. Retain a stated generic "
        "medicine "
        "form/class as its value even if insufficient_detail. Never turn 'do not know' "
        "into absent; never turn 'not provided' into unknown or absent. 'No known "
        "allergies' and 'do not know of any allergies' deny known allergies; they do "
        "not mean the patient cannot remember the allergy history. Dose is an amount "
        "with unit, never a frequency or unspecified count such as several. "
        "Keep all numbers/units and timing qualifiers. For a certainty field copy "
        "the explicit hedge. Set uncertainty.explicit=true only for an explicit "
        "hedge about a reported event, with its exact evidence; otherwise false/'', "
        "which only means no expressed hedge, not certainty of clinical truth. "
        "Only JSON, no reasoning, explanations or follow-up questions.\n"
        + json.dumps(
            {"question": case["question"], "fields": case["fields"], "answer": text},
            ensure_ascii=False,
        )
    )
