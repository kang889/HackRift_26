import assert from "node:assert/strict";
import { test } from "node:test";
import { createMockApi } from "./mock.ts";

const audio = new Blob(["x"]);

test("a draft never advances; only an exact-revision confirm does", async () => {
  const api = createMockApi(0);
  const { question } = await api.confirmLanguage("en");
  const draft = await api.answer(question.id, audio);
  assert.equal(draft.status, "pending_confirmation");
  assert.equal(draft.progress.answered, 0);
  assert.equal(draft.next_question, null);

  const { id, revision } = draft.pending_answer!;
  const fixed = await api.correct(id, revision, "typed");
  await assert.rejects(api.decide(id, revision, "confirm"), /stale/);
  const done = await api.decide(id, fixed.pending_answer!.revision, "confirm");
  assert.equal(done.status, "saved");
  assert.equal(done.progress.answered, 1);
});

test("reject keeps the question; one clarification; skip advances", async () => {
  const api = createMockApi(0);
  const { question } = await api.confirmLanguage("en");
  const draft = await api.answer(question.id, audio);
  const rejected = await api.decide(draft.pending_answer!.id, 1, "reject");
  assert.equal(rejected.progress.answered, 0);

  const second = await api.answer(question.id, audio);
  const next = await api.decide(second.pending_answer!.id, 1, "confirm");
  const meds = next.next_question!;
  const clarify = await api.answer(meds.id, audio);
  assert.equal(clarify.status, "clarify");
  const skipped = await api.decideQuestion(
    meds.id,
    clarify.question_revision,
    "skip",
  );
  assert.equal(skipped.progress.answered, 2);
});

test("a typed answer becomes a draft that still needs confirming", async () => {
  const api = createMockApi(0);
  const { question } = await api.confirmLanguage("en");
  const draft = await api.answerText(
    question!.id,
    question!.revision,
    " Headache ",
  );
  assert.equal(draft.status, "pending_confirmation");
  assert.equal(draft.pending_answer!.native_transcript, "Headache");
  assert.equal(draft.progress.answered, 0);
  // A draft is waiting, so a second typed answer is stale.
  await assert.rejects(
    api.answerText(question!.id, question!.revision, "again"),
    /stale/,
  );
  const done = await api.decide(draft.pending_answer!.id, 1, "confirm");
  assert.equal(done.progress.answered, 1);
});
