"""Deterministic English history summary (R5-05). Templates only, no LLM."""

from app.survey import Survey

SHOWN = {"absent": "none reported", "unknown": "not known", "declined": "declined"}


def _values(question, fields):
    parts = []
    for spec in question.fields:
        item = (fields or {}).get(spec.name)
        if not item or item["assertion"] == "insufficient_detail":
            shown = "not provided"
        elif item["assertion"] == "present":
            shown = item["value"]
        else:
            shown = SHOWN[item["assertion"]]
        parts.append(f"{spec.label}: {shown}")
    return "; ".join(parts)


def make_summarizer(survey: Survey):
    def summarize(session) -> str:
        lines = [f"Interview status: {session.status}"]
        if not survey.reviewed:
            lines.append("Questionnaire NOT clinically reviewed. Prototype only.")
        for question in survey.questions:
            record = session.answers.get(question.id)
            head = question.text["en"]
            if record is None:
                body = "NOT ASKED OR NOT ANSWERED"
                pending = session.pending
                if pending and pending["question_id"] == question.id:
                    draft = pending["provisional_interpretation"]["fields"]
                    body = f"UNCONFIRMED DRAFT: {_values(question, draft)}"
            elif record["status"] == "patient_confirmed":
                body = f"Patient confirmed: {_values(question, record['value'])}"
            elif record["status"] in {"skipped", "declined"}:
                body = f"{record['status'].upper()} by patient"
            else:
                body = f"UNRESOLVED ({record['status']})"
                draft = (record["unconfirmed_draft"] or {}).get("fields")
                if draft:
                    body += f"; unconfirmed draft: {_values(question, draft)}"
            if record:
                if (record["uncertainty"] or {}).get("explicit"):
                    body += " [patient expressed uncertainty]"
                check = record["paramedic_verification_status"]
                if check != "not_reviewed":
                    body += f" [paramedic: {check}]"
                elif record["needs_paramedic_verification"]:
                    body += " [needs paramedic verification]"
            lines.append(f"- {head} {body}")
        if survey.not_asked:
            lines.append(
                "Not asked by this questionnaire: " + ", ".join(survey.not_asked)
            )
        return "\n".join(lines)

    return summarize
