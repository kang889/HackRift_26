import assert from "node:assert/strict";
import { test } from "node:test";
import { languageFeedback } from "./language-feedback.ts";

test("uncertain Chinese remains visible but requires manual selection", () => {
  const feedback = languageFeedback({
    language: "zh",
    needs_manual_selection: true,
  });
  assert.equal(feedback.suggestion, "zh");
  assert.match(feedback.message!, /中文/);
  assert.match(feedback.message!, /unsure/);
});

test("confident Chinese is a suggestion, not an automatic language change", () => {
  const feedback = languageFeedback({
    language: "zh",
    needs_manual_selection: false,
  });
  assert.equal(feedback.suggestion, "zh");
  assert.equal(feedback.message, null);
});

test("unsupported predictions offer retry and manual choice", () => {
  const feedback = languageFeedback({
    language: null,
    needs_manual_selection: true,
  });
  assert.equal(feedback.suggestion, null);
  assert.match(feedback.message!, /supported language/);
});
