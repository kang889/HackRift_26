"""English confirmation wording shared by R1 and the AI service gateway.

R1 owns the template and labels. The gateway uses the same functions to fill
and back-translate the sentence inside the answer call, and R1 only uses that
translation if its own English sentence is identical.
"""

from app.survey import unsatisfied

SHOWN = {"absent": "none", "unknown": "not known"}


def answer_summary(fields, labels):
    """Input: fields + [(name, label)] in question order | Action: summarise |
    Output: "Label: value; ..." or None when there are no fields."""
    if not fields:
        return None
    parts = []
    for name, label in labels:
        item = fields.get(name)
        if not item or item["assertion"] == "insufficient_detail":
            shown = "not provided"
        elif item["assertion"] == "present":
            shown = item["value"] or "not provided"
        else:
            shown = SHOWN.get(item["assertion"], "declined")
        parts.append(f"{label}: {shown}")
    return "; ".join(parts)


def fill(template, answer):
    """Input: template with {answer} + text | Action: substitute | Output: str.

    Plain replacement (not str.format), so a template can never reach object
    attributes.
    """
    return template.replace("{answer}", str(answer))


def prepare_english(spec, fields, english, native):
    """Input: confirmation spec + inference output | Action: build the sentence |
    Output: English sentence, or None if R1 would ask a clarification instead."""
    if unsatisfied(fields, spec["required"]):
        return None
    labels = [(item["name"], item["label"]) for item in spec["labels"]]
    return fill(spec["template"], answer_summary(fields, labels) or english or native)
