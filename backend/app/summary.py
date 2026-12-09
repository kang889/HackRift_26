"""Deterministic English handover from the persisted answer revisions."""

import json

from app.handover_answers import review_answers

ASSERTIONS = {
    "absent": "none reported",
    "unknown": "patient does not know",
    "declined": "declined",
    "insufficient_detail": "insufficient detail",
}
DECISIONS = {
    "patient_confirmed": "Patient confirmed",
    "pending_confirmation": "UNCONFIRMED DRAFT",
    "incomplete": "Incomplete draft, awaiting clarification",
    "unsure": "Patient unsure",
    "unresolved": "Unresolved",
    "skipped": "SKIPPED by patient",
    "declined": "DECLINED by patient",
    "not_asked": "Not asked",
    "not_answered": "Asked, awaiting an answer",
}


def _answer_text(answer):
    status = answer["status"]
    text = DECISIONS[status]
    contributor = answer["contributor"]
    if status == "patient_confirmed" and contributor["entered_by"] == "helper":
        text = "Relayed and confirmed by helper"
    if answer["has_fields"]:
        parts = []
        for field in answer["fields"]:
            value = field["value"] if field["assertion"] == "present" else None
            shown = value or ASSERTIONS.get(field["assertion"], "not provided")
            parts.append(f"{field['label']}: {shown}")
        if status in {"unsure", "unresolved"}:
            text += " (unconfirmed draft)"
        text += ": " + "; ".join(parts)
    elif status in {"pending_confirmation", "incomplete", "unresolved", "unsure"}:
        # Preserve untranslated speech as source material without implying a fact.
        excerpt = answer["english_translation"] or answer["transcript"]
        if excerpt:
            language = (
                "en" if answer["english_translation"] else answer["source_language"]
            )
            text += f" (unconfirmed source, {language}): " + json.dumps(
                excerpt, ensure_ascii=False
            )
    if contributor["entered_by"] == "helper":
        text += (
            f" [patient-reported, entered by {contributor['relationship'] or 'helper'}]"
        )
    if answer["uncertainty"]["explicit"]:
        text += " [patient expressed uncertainty]"
    if answer["revision"] is not None:
        ref = f"{answer['question_id']}, revision {answer['revision']}"
        if answer["answer_id"]:
            ref += f", answer {answer['answer_id']}"
        text += f" [source: {ref}]"
    if answer["verification"] != "not_reviewed":
        text += f" [paramedic: {answer['verification']}]"
    elif status == "patient_confirmed":
        text += (
            " [needs paramedic verification]"
            if answer["needs_verification"]
            else " [paramedic: not reviewed]"
        )
    return text


def _helper_text(account):
    relationship = account["relationship"] or "helper"
    kind = "observation" if account["source_kind"] == "observation" else "account"
    label = f"{relationship.capitalize()} {kind}"
    native = account["native_text"]
    quoted = json.dumps(native, ensure_ascii=False)
    if account["source_language"] != "en":
        translation = account["english_translation"]
        if translation:
            quoted = f"{json.dumps(translation, ensure_ascii=False)} (AI translation)"
        else:
            language = account["source_language"] or "language unknown"
            label += f" ({language}, translation unavailable)"
    check = account["paramedic_verification_status"] or "not_reviewed"
    return f"  {label}: {quoted} [paramedic: {check.replace('_', ' ')}]"


def format_summary(session, survey, answers):
    lines = [f"Interview status: {session.status}"]
    if session.respondent == "helper":
        lines.append("Answered by: Helper relaying the patient's answers.")
    elif session.respondent == "patient":
        lines.append("Answered by: Patient.")
    if not survey.reviewed:
        lines.append("Questionnaire NOT clinically reviewed. Prototype only.")
    for answer in answers:
        lines.append(f"- {answer['question']} {_answer_text(answer)}")
        for account in answer["helper_accounts"]:
            lines.append(_helper_text(account))
        if any(account["disputed"] for account in answer["helper_accounts"]):
            lines.append("  Disputed account. Paramedic clarification needed.")
    if survey.not_asked:
        lines.append("Not asked by this questionnaire: " + ", ".join(survey.not_asked))
    return "\n".join(lines)


def make_summarizer(survey):
    def summarize(session):
        return format_summary(session, survey, review_answers(session, survey))

    return summarize
