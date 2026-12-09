"use client";

import type { QuestionAction } from "@/lib/types";

// Figma wording (English). Other languages show it with the untranslated notice
// until the reviewed translations exist; none are invented here.
const ABOUT: Record<string, { yes: string }> = {
  past_medical_history: { yes: "Yes, has medical conditions" },
  medications: { yes: "Yes, taking medicines" },
  allergies: { yes: "Yes, has allergies" },
};

export const isHistoryQuestion = (id: string) => id in ABOUT;

export function HistoryChoice({
  questionId,
  disabled,
  onYes,
  onPick,
}: {
  questionId: string;
  disabled: boolean;
  onYes: () => void;
  onPick: (action: QuestionAction) => void;
}) {
  return (
    <div className="grid gap-3" lang="en">
      <button
        type="button"
        className="voice-status-card"
        data-tone="yes"
        disabled={disabled}
        onClick={onYes}
      >
        <b>{ABOUT[questionId].yes} →</b>
        <small>Add details to the handoff</small>
      </button>
      <button
        type="button"
        className="voice-status-card"
        data-tone="none"
        disabled={disabled}
        onClick={() => onPick("none")}
      >
        <b>Confirmed None</b>
        <small>You know the patient has none</small>
      </button>
      <button
        type="button"
        className="voice-status-card"
        data-tone="unsure"
        disabled={disabled}
        onClick={() => onPick("unresolved")}
      >
        <b>Not Sure / Don&apos;t Know</b>
        <small>You cannot confirm this right now</small>
      </button>
    </div>
  );
}
