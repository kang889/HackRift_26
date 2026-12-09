import assert from "node:assert/strict";
import test from "node:test";
import { alertsFor } from "./alerts.ts";
import type { ReviewAnswer } from "./review.ts";

const answer = (
  question_id: string,
  english: string | null,
  fields: Partial<ReviewAnswer["fields"][number]>[] = [],
  status: ReviewAnswer["status"] = "patient_confirmed",
) =>
  ({
    question_id,
    status,
    english_translation: english,
    fields: fields.map((f) => ({
      name: "x",
      label: "",
      evidence: "",
      value: null,
      assertion: "present",
      ...f,
    })),
  }) as ReviewAnswer;

test("outcome A: chest pain, breathing, blood thinner, 8/10", () => {
  const pins = alertsFor([
    answer("chief_complaint", "Tight chest pain and shortness of breath"),
    answer("medications", null, [{ value: "Warfarin" }]),
    answer("pain_location_severity", null, [
      { name: "pain_severity", value: "8/10" },
    ]),
  ]);
  assert.deepEqual(pins, [
    "Blood thinners",
    "Chest pain",
    "Breathing difficulty",
    "High severity (≥7/10)",
  ]);
});

test("outcome B and C: confirmed none and unknown raise no pins", () => {
  assert.deepEqual(
    alertsFor([
      answer("chief_complaint", "Cut on my arm"),
      answer("allergies", null, [{ assertion: "absent" }]),
      answer("medications", null, [{ assertion: "unknown" }], "unsure"),
      answer("pain_location_severity", null, [
        { name: "pain_severity", value: "3/10" },
      ]),
    ]),
    [],
  );
});

test("a reported allergy raises a pin; a skipped answer does not", () => {
  assert.deepEqual(
    alertsFor([answer("allergies", null, [{ value: "Latex" }])]),
    ["Allergy reported"],
  );
  assert.deepEqual(
    alertsFor([answer("chief_complaint", "chest pain", [], "skipped")]),
    [],
  );
});
