import type { Language, Respondent } from "./types.ts";

export type ReviewStatus =
  | "patient_confirmed"
  | "pending_confirmation"
  | "incomplete"
  | "not_answered"
  | "not_asked"
  | "unsure"
  | "unresolved"
  | "skipped"
  | "declined";
export type ReviewField = {
  name: string;
  label: string;
  assertion:
    "present" | "absent" | "unknown" | "declined" | "insufficient_detail";
  value: string | null;
  evidence: string;
};
export type ReviewAnswer = {
  question_id: string;
  title: string;
  question: string;
  status: ReviewStatus;
  fields: ReviewField[];
  transcript: string | null;
  english_translation: string | null;
  source_language: Language | null;
  contributor: {
    source: string | null;
    entered_by: string | null;
    relationship: string | null;
  };
  uncertainty: { explicit: boolean; evidence: string };
  validation_issues: string[];
  decided_at: string | null;
  revision: number | null;
  verification: string;
  needs_verification: boolean;
  helper_accounts: {
    relationship: string;
    source_kind: string;
    source_language: Language;
    native_text: string;
    english_translation?: string | null;
    disputed: boolean;
    recorded_at: string;
    paramedic_verification_status: string;
  }[];
};
export type SessionReview = {
  session_id: string;
  status: "active" | "complete" | "stopped";
  language: Language | null;
  created_at: string;
  completed_at: string | null;
  survey_version: string;
  respondent?: Respondent | null;
  clinically_reviewed: boolean;
  answers: ReviewAnswer[];
  not_asked: string[];
  summary_en: string;
};

export const REVIEW_LABELS: Record<ReviewStatus, string> = {
  patient_confirmed: "Patient confirmed",
  pending_confirmation: "Unconfirmed draft",
  incomplete: "Incomplete draft",
  not_answered: "Not answered",
  not_asked: "Not asked",
  unsure: "Patient unsure",
  unresolved: "Needs clarification",
  skipped: "Skipped by patient",
  declined: "Declined by patient",
};

export function fieldText(field: ReviewField): string {
  switch (field.assertion) {
    case "present":
      return field.value || "Not provided";
    case "absent":
      return "None reported";
    case "unknown":
      return "Patient does not know";
    case "declined":
      return "Patient declined to answer";
    default:
      return "Not provided";
  }
}

export function needsAttention(answer: ReviewAnswer): boolean {
  return (
    answer.status !== "patient_confirmed" ||
    answer.verification !== "verified" ||
    answer.helper_accounts.some((account) => account.disputed)
  );
}
