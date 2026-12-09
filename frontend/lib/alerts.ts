import type { ReviewAnswer } from "./review.ts";

// Pins from the Figma user journey. Matching is plain English keywords on the
// English side of the answers: PROTOTYPE RULES, they need clinical sign-off (R5).
// Drafts count too: showing a possible alert is safer than hiding one.
const BLOOD_THINNERS =
  /warfarin|coumadin|apixaban|eliquis|rivaroxaban|xarelto|dabigatran|clopidogrel|plavix|heparin|enoxaparin|blood thinner|anticoag/i;

function text(answers: ReviewAnswer[], id: string): string {
  const answer = answers.find(
    (a) => a.question_id === id && !["skipped", "declined"].includes(a.status),
  );
  if (!answer) return "";
  return [
    answer.english_translation,
    ...answer.fields
      .filter((f) => f.assertion === "present")
      .map((f) => f.value),
  ]
    .filter(Boolean)
    .join(" ");
}

export function severityOf(answers: ReviewAnswer[]): number | null {
  const field = answers
    .flatMap((a) => a.fields)
    .find((f) => f.name === "pain_severity" && f.assertion === "present");
  const match = field?.value?.match(/^\d+/);
  return match ? Number(match[0]) : null;
}

export function alertsFor(answers: ReviewAnswer[]): string[] {
  const complaint = text(answers, "chief_complaint");
  const pins: string[] = [];
  const allergies = answers.find((a) => a.question_id === "allergies");
  if (allergies?.fields.some((f) => f.assertion === "present"))
    pins.push("Allergy reported");
  if (BLOOD_THINNERS.test(text(answers, "medications")))
    pins.push("Blood thinners");
  if (
    /chest/i.test(complaint) &&
    /pain|tight|pressure|discomfort/i.test(complaint)
  )
    pins.push("Chest pain");
  if (/breath/i.test(complaint)) pins.push("Breathing difficulty");
  const severity = severityOf(answers);
  if (severity !== null && severity >= 7) pins.push("High severity (≥7/10)");
  return pins;
}
