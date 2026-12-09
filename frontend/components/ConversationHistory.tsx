"use client";

import { useState } from "react";
import { fieldText, REVIEW_LABELS, type SessionReview } from "@/lib/review";
import type { Language } from "@/lib/types";
import { uiCopy } from "@/lib/ui-copy";
import { voiceCopy } from "@/lib/voice-copy";

export function ConversationHistory({
  language,
  load,
  disabled,
  onReview,
}: {
  language: Language;
  load: () => Promise<SessionReview>;
  disabled: boolean;
  onReview: () => void;
}) {
  const [review, setReview] = useState<SessionReview | null>(null);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  const voice = voiceCopy(language);
  const copy = uiCopy(language);
  const earlier = review?.answers.filter(
    (answer) =>
      ![
        "not_asked",
        "not_answered",
        "pending_confirmation",
        "incomplete",
      ].includes(answer.status),
  );

  async function getHistory() {
    if (loading) return;
    setLoading(true);
    setFailed(false);
    try {
      setReview(await load());
    } catch {
      setFailed(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <details
      className="voice-history"
      onToggle={(event) => {
        if (event.currentTarget.open) void getHistory();
      }}
    >
      <summary>{voice.history}</summary>
      <div className="voice-history-content">
        {loading && <p role="status">{copy.status.processing}</p>}
        {failed && <p role="alert">{copy.unreachable}</p>}
        {!loading && !failed && earlier?.length === 0 && (
          <p>{voice.emptyHistory}</p>
        )}
        {!loading && !failed && !!earlier?.length && (
          <ol className="voice-transcript" lang="en">
            {earlier.map((answer) => (
              <li key={answer.question_id}>
                <p>
                  <strong>Lantern</strong> <span>{answer.question}</span>
                </p>
                <p>
                  <strong>
                    {answer.status === "patient_confirmed" &&
                    answer.contributor.entered_by === "helper"
                      ? "Confirmed by helper"
                      : REVIEW_LABELS[answer.status]}
                  </strong>
                  {answer.transcript ? (
                    <span lang={answer.source_language ?? undefined}>
                      {answer.transcript}
                    </span>
                  ) : (
                    answer.status === "patient_confirmed" && (
                      <span>
                        {answer.fields
                          .map((field) => `${field.label}: ${fieldText(field)}`)
                          .join(" · ")}
                      </span>
                    )
                  )}
                </p>
              </li>
            ))}
          </ol>
        )}
        <button
          type="button"
          className="voice-link"
          disabled={disabled}
          onClick={onReview}
        >
          {copy.review}
        </button>
      </div>
    </details>
  );
}
