import assert from "node:assert/strict";
import { test } from "node:test";
import {
  createDebugStore,
  endpointTemplate,
  responseDebugData,
  safeDebugData,
} from "./debug.ts";

test("trace drops credentials, identifiers, recordings and medical text", () => {
  const input = {
    language: "zh",
    score: 0.6735,
    supported: false,
    detected_label: "ja: Japanese",
    needs_manual_selection: true,
    session_token: "secret-token",
    authorization: "Bearer secret-token",
    native_transcript: "sensitive patient words",
    answer_en: "private answer",
    audio_base64: "recording-data",
    value: "a medical fact",
    evidence: "a quote",
    constructor: "prototype-key",
    headers: { token: "private" },
  };
  const store = createDebugStore();
  store.push("response", input);
  const text = JSON.stringify(store.getSnapshot());
  for (const value of [
    "secret-token",
    "sensitive",
    "private",
    "recording-data",
    "medical fact",
    "a quote",
    "prototype-key",
  ]) {
    assert.equal(text.includes(value), false, value);
  }
  assert.equal(store.getSnapshot()[0].data.score, 0.6735);
  assert.equal(store.getSnapshot()[0].data.detected_label, "ja: Japanese");
});

test("endpoint traces redact IDs and query values", () => {
  const path =
    "sessions/secret-session/answers/secret-pending/confirm?token=private";
  assert.equal(
    endpointTemplate(path),
    "/sessions/:session/answers/:pending/confirm",
  );
  assert.equal(
    safeDebugData({ endpoint: endpointTemplate(path) }).endpoint,
    "/sessions/:session/answers/:pending/confirm",
  );
  assert.equal(endpointTemplate("anything-secret"), "/unknown");
});

test("response summary keeps diagnostic state without raw interpretation content", () => {
  const summary = responseDebugData({
    status: "pending_confirmation",
    language_revision: 1,
    progress: { answered: 0, total: 5 },
    pending_answer: {
      revision: 2,
      native_transcript: "secret native",
      provisional_interpretation: {
        fields: { name: { value: "private medicine" } },
        uncertainty: { explicit: true },
      },
      validation_issues: ["medicine:review_needed"],
    },
  });
  assert.equal(summary.has_pending_answer, true);
  assert.equal(summary.pending_revision, 2);
  assert.equal(summary.issues_count, 1);
  assert.equal(summary.uncertainty_explicit, true);
  assert.equal(JSON.stringify(summary).includes("secret"), false);
  assert.equal(JSON.stringify(summary).includes("medicine"), false);
});

test("history is bounded and clearing removes every event", () => {
  const store = createDebugStore(2);
  let updates = 0;
  const unsubscribe = store.subscribe(() => updates++);
  for (const state of ["idle", "starting", "recording"])
    store.push("recorder", { state });
  assert.equal(store.getSnapshot().length, 2);
  assert.equal(store.getSnapshot()[0].data.state, "starting");
  assert.equal(updates, 3);
  store.clear();
  assert.equal(store.getSnapshot().length, 0);
  unsubscribe();
  store.push("ui", { screen: "language" });
  assert.equal(updates, 4);
});

test("arbitrary error text and invalid numbers are not recorded", () => {
  assert.deepEqual(
    safeDebugData({
      error_code: "my private patient details",
      score: Number.NaN,
      status: "secret-token",
      duration_ms: Infinity,
      language: "private",
    }),
    {},
  );
  assert.equal(
    responseDebugData({ error: "language_sample_too_short" }).error_code,
    "language_sample_too_short",
  );
});
