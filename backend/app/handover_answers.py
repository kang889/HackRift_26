"""Select source fields shared by the handover and its English summary."""


def review_answers(session, survey):
    answers = []
    for index, question in enumerate(survey.questions):
        record = session.answers.get(question.id)
        pending = (
            session.pending
            if (session.pending or {}).get("question_id") == question.id
            else None
        )
        partial = session.partial if index == session.current_index else None
        if record:
            status = record["status"]
        elif pending:
            status = "pending_confirmation"
        elif partial:
            status = "incomplete"
        elif index == session.current_index and session.question_reply:
            status = "not_answered"
        else:
            status = "not_asked"
        draft = (
            (record or {}).get("unconfirmed_draft")
            or (pending or {}).get("provisional_interpretation")
            or {}
        )
        confirmed = status == "patient_confirmed"
        values = (record or {}).get("value") if confirmed else draft.get("fields")
        values = values or (partial or {}).get("fields") or {}
        source = record or pending or {}
        uncertainty = (
            source.get("uncertainty")
            or draft.get("uncertainty")
            or (partial or {}).get("uncertainty")
            or {}
        )
        answers.append(
            {
                "question_id": question.id,
                "title": (
                    "Pain location and severity"
                    if question.type == "pain_map"
                    else question.id.replace("_", " ").title()
                ),
                "question": question.text["en"],
                "status": status,
                "has_fields": bool(values),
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
                "answer_id": source.get("pending_id") or source.get("id"),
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
                            "english_translation",
                            "disputed",
                            "recorded_at",
                            "paramedic_verification_status",
                        )
                    }
                    for account in session.helper_accounts.get(question.id, [])
                ],
            }
        )
    return answers
