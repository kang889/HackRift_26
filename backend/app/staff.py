"""Staff-only views of persisted interview evidence."""

import hashlib
import json

from app.handover_answers import review_answers
from app.review import build_review


def review_version(session, question_id):
    evidence = [
        session.answers[question_id],
        session.helper_accounts.get(question_id, []),
    ]
    data = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def review_flags(answer, session_status):
    flags = []
    if answer["verification"] == "needs_correction":
        flags.append("Correction requested")
    if any(account["disputed"] for account in answer["helper_accounts"]):
        flags.append("Disputed account")
    if answer["status"] == "not_asked" and session_status == "active":
        return flags
    if answer["uncertainty"]["explicit"] or answer["validation_issues"]:
        flags.append("Clarification needed")
    if answer["status"] != "patient_confirmed":
        flags.append("Unresolved answer")
    if answer["verification"] != "verified" and answer["question_id"] in {
        "medications",
        "allergies",
    }:
        flags.append(
            "Medication review"
            if answer["question_id"] == "medications"
            else "Allergy review"
        )
    return flags


def staff_review(session, survey):
    review = build_review(session, survey)
    for answer in review["answers"]:
        key = answer["question_id"]
        record = session.answers.get(key)
        answer["flags"] = review_flags(answer, session.status)
        answer["staff_review"] = (
            {
                "version": review_version(session, key),
                "reviewer": record.get("paramedic_reviewer"),
                "note": record.get("paramedic_note"),
                "reviewed_at": record.get("paramedic_reviewed_at"),
                "prior_decisions": record.get("paramedic_prior_decisions", []),
            }
            if record
            else None
        )
    return review


def interview_page(store, survey_for, offset, limit, attention_only):
    # Apply the queue filter before pagination so each page contains matching cases.
    start = 0 if attention_only else offset
    skip = offset if attention_only else 0
    rows = []
    batch_size = max(20, limit + 1)
    while len(rows) <= limit:
        sessions = store.page(start, batch_size)
        for session in sessions:
            answers = review_answers(session, survey_for(session))
            flags = list(
                dict.fromkeys(
                    flag for a in answers for flag in review_flags(a, session.status)
                )
            )
            if attention_only and not flags:
                continue
            if skip:
                skip -= 1
                continue
            rows.append(
                {
                    "session_id": session.id,
                    "status": session.status,
                    "created_at": session.created_at,
                    "language": session.language,
                    "flags": flags,
                }
            )
            if len(rows) > limit:
                break
        if len(sessions) < batch_size:
            break
        start += batch_size
    return {"interviews": rows[:limit], "has_more": len(rows) > limit}
