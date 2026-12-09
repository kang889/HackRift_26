"use client";

import { shellCopy } from "@/lib/shell-copy";
import type { Language, QuestionAction } from "@/lib/types";

const IDS = ["past_medical_history", "medications", "allergies"] as const;
type Id = (typeof IDS)[number];

export const isHistoryQuestion = (id: string): id is Id =>
  (IDS as readonly string[]).includes(id);

export function HistoryChoice({
  language,
  questionId,
  disabled,
  onYes,
  onPick,
}: {
  language: Language;
  questionId: Id;
  disabled: boolean;
  onYes: () => void;
  onPick: (action: QuestionAction) => void;
}) {
  const copy = shellCopy(language);
  return (
    <div className="grid gap-3" lang={language}>
      <button
        type="button"
        className="voice-status-card"
        data-tone="yes"
        disabled={disabled}
        onClick={onYes}
      >
        <b>{copy.yes[questionId]} →</b>
        <small>{copy.yesSub}</small>
      </button>
      <button
        type="button"
        className="voice-status-card"
        data-tone="none"
        disabled={disabled}
        onClick={() => onPick("none")}
      >
        <b>{copy.none}</b>
        <small>{copy.noneSub}</small>
      </button>
      <button
        type="button"
        className="voice-status-card"
        data-tone="unsure"
        disabled={disabled}
        onClick={() => onPick("unresolved")}
      >
        <b>{copy.unsure}</b>
        <small>{copy.unsureSub}</small>
      </button>
    </div>
  );
}
