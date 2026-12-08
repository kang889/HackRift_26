"""Read-only, session-scoped handover. Never promotes drafts to saved facts."""

from app.summary import make_summarizer


def build_review(session, survey):
    answers = []
    for index, question in enumerate(survey.questions):
        record = session.answers.get(question.id)
        pending = (
            session.pending
            if (session.pending or {}).get("question_id") == question.id
            else None
        )
        partial = session.partial if index == session.current_index else None
        status = (
            record["status"]
            if record
            else (
                "pending_confirmation"
                if pending
                else "incomplete"
                if partial
                else "not_answered"
            )
        )
        draft = (
            (record or {}).get("unconfirmed_draft")
            or (pending or {}).get("provisional_interpretation")
            or {}
        )
        confirmed = status == "patient_confirmed"
        values = (record or {}).get("value") if confirmed else draft.get("fields")
        values = values or (partial or {}).get("fields") or {}
        source = record or pending or {}
        uncertainty = source.get("uncertainty") or draft.get("uncertainty") or {}
        answers.append(
            {
                "question_id": question.id,
                "title": question.id.replace("_", " ").title(),
                "question": question.text["en"],
                "status": status,
                "fields": [
                    {
                        "name": spec.name,
                        "label": spec.label,
                        "assertion": (values.get(spec.name) or {}).get(
                            "assertion", "insufficient_detail"
                        ),
                        "value": (values.get(spec.name) or {}).get("value"),
                        "evidence": (values.get(spec.name) or {}).get("evidence", ""),
                    }
                    for spec in question.fields
                ],
                "transcript": source.get("transcript")
                or source.get("native_transcript")
                or (partial or {}).get("native"),
                "english_translation": source.get("english_translation")
                or (partial or {}).get("english"),
                "source_language": source.get("source_language") or session.language,
                "contributor": {
                    key: (
                        source.get("contributor")
                        or (partial or {}).get("contributor")
                        or {}
                    ).get(key)
                    for key in ("source", "entered_by", "relationship")
                },
                "uncertainty": {
                    "explicit": bool(uncertainty.get("explicit")),
                    "evidence": uncertainty.get("evidence", ""),
                },
                "validation_issues": source.get("validation_issues")
                or (partial or {}).get("issues")
                or [],
                "decided_at": (record or {}).get("decided_at"),
                "revision": source.get("revision"),
                "verification": (record or {}).get(
                    "paramedic_verification_status", "not_reviewed"
                ),
                "needs_verification": (record or {}).get(
                    "needs_paramedic_verification", True
                ),
                "helper_accounts": [
                    {
                        key: account.get(key)
                        for key in (
                            "relationship",
                            "source_kind",
                            "source_language",
                            "native_text",
                            "disputed",
                            "recorded_at",
                            "paramedic_verification_status",
                        )
                    }
                    for account in session.helper_accounts.get(question.id, [])
                ],
            }
        )
    return {
        "session_id": session.id,
        "status": session.status,
        "language": session.language,
        "created_at": session.created_at,
        "completed_at": session.completed_at,
        "survey_version": session.survey_version,
        "clinically_reviewed": survey.reviewed,
        "answers": answers,
        "not_asked": list(survey.not_asked),
        "summary_en": make_summarizer(survey)(session),
    }
