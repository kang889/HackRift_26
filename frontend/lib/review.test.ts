import assert from "node:assert/strict";
import { test } from "node:test";
import { fieldText, needsAttention, type ReviewField } from "./review.ts";
import { createMockApi } from "./mock.ts";

test("review distinguishes negative, unknown, declined and missing assertions", () => {
  const field = (assertion: ReviewField["assertion"]): ReviewField => ({
    name: "medicine",
    label: "Medicine",
    assertion,
    value: null,
    evidence: "",
  });
  assert.equal(fieldText(field("absent")), "None reported");
  assert.equal(fieldText(field("unknown")), "Patient does not know");
  assert.equal(fieldText(field("declined")), "Patient declined to answer");
  assert.equal(fieldText(field("insufficient_detail")), "Not provided");
  assert.equal(fieldText({ ...field("present"), value: "5 mg" }), "5 mg");
});

test("browser demo review preserves drafts, confirmation and skipped statuses", async () => {
  const api = createMockApi(0);
  const { question } = await api.confirmLanguage("en");
  const draft = await api.answer(question.id, new Blob(["x"]));
  const pending = draft.pending_answer!;
  let review = await api.review();
  assert.equal(review.answers[0].status, "pending_confirmation");
  assert.ok(needsAttention(review.answers[0]));
  assert.equal((await api.view()).progress.answered, 0);
  const next = await api.decide(pending.id, pending.revision, "confirm");
  await api.decideQuestion(
    next.next_question!.id,
    next.next_question!.revision,
    "skip",
  );
  review = await api.review();
  assert.equal(review.answers[0].status, "patient_confirmed");
  assert.equal(review.answers[1].status, "skipped");
  assert.equal(review.answers[1].transcript, null);
  assert.equal(review.answers[2].status, "not_answered");
  assert.ok(
    needsAttention(review.answers[0]),
    "patient confirmation is not paramedic verification",
  );
  assert.equal(
    needsAttention({ ...review.answers[0], verification: "verified" }),
    false,
  );
  await api.stop();
  assert.equal((await api.review()).status, "stopped");
});
