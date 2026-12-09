"""Read-only, session-scoped handover. Never promotes drafts to saved facts."""

from app.handover_answers import review_answers
from app.intake import INTAKE_VERSION
from app.summary import format_summary


def build_review(session, survey):
    answers = review_answers(session, survey)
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
        "summary_en": format_summary(session, survey, answers),
        **(
            {"respondent": session.respondent}
            if session.survey_version == INTAKE_VERSION
            else {}
        ),
    }
