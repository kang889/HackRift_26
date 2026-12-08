import assert from "node:assert/strict";
import { test } from "node:test";
import { createHttpApi } from "./http.ts";

test("a retry after a lost reply reuses the request ID", async () => {
  const sent: string[] = [];
  let lose = true;
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/sessions")) {
      return Response.json({ session_id: "s", session_token: "t" });
    }
    sent.push(JSON.parse(String(init!.body)).request_id);
    if (lose) {
      lose = false;
      throw new TypeError("network");
    }
    return Response.json({ status: "saved" });
  };

  const api = createHttpApi();
  await api.createSession();
  await assert.rejects(api.decide("p", 1, "confirm"), /failed_0/);
  await api.decide("p", 1, "confirm");
  await api.decide("p", 2, "confirm");
  assert.equal(sent[0], sent[1]);
  assert.notEqual(sent[1], sent[2]);
});

test("same clip retries keep their ID, but new equal-size clips do not collide", async () => {
  const sent: string[] = [];
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/sessions"))
      return Response.json({ session_id: "s", session_token: "t" });
    sent.push(String((init!.body as FormData).get("request_id")));
    throw new TypeError("lost response");
  };
  const api = createHttpApi();
  await api.createSession();
  const first = new Blob(["abc"]);
  const second = new Blob(["xyz"]);
  await assert.rejects(api.answer("q", first));
  await assert.rejects(api.answer("q", first));
  await assert.rejects(api.answer("q", second));
  assert.equal(sent[0], sent[1]);
  assert.notEqual(sent[1], sent[2]);
});

test("a rejected request does not retain its idempotency key", async () => {
  const sent: string[] = [];
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/sessions"))
      return Response.json({ session_id: "s", session_token: "t" });
    sent.push(JSON.parse(String(init!.body)).request_id);
    return Response.json({}, { status: sent.length === 1 ? 422 : 200 });
  };
  const api = createHttpApi();
  await api.createSession();
  await assert.rejects(api.decide("p", 1, "confirm"));
  await api.decide("p", 1, "confirm");
  assert.notEqual(sent[0], sent[1]);
});

test("prompt fetch uses authentication and observes cancellation", async () => {
  let signal: AbortSignal | undefined;
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/sessions"))
      return Response.json({ session_id: "s", session_token: "t" });
    signal = init!.signal as AbortSignal;
    assert.equal(
      (init!.headers as Record<string, string>).authorization,
      "Bearer t",
    );
    return new Response(new Blob(["audio"]));
  };
  const api = createHttpApi();
  await api.createSession();
  const controller = new AbortController();
  await api.promptAudio("p", controller.signal);
  controller.abort();
  assert.ok(signal!.aborted);
});

test("late language detection cannot roll back a confirmed language revision", async () => {
  let resolveDetection!: (response: Response) => void;
  const revisions: number[] = [];
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/sessions")) {
      return Response.json({ session_id: "s", session_token: "t" });
    }
    if (String(url).endsWith("/detect-language")) {
      return new Promise<Response>((resolve) => {
        resolveDetection = resolve;
      });
    }
    const body = JSON.parse(String(init!.body));
    revisions.push(body.expected_language_revision);
    return Response.json({ language_revision: revisions.length });
  };
  const api = createHttpApi();
  await api.createSession();
  const detection = api.detectLanguage(
    new Blob(["fictional"], { type: "audio/wav" }),
  );
  await api.confirmLanguage("zh");
  resolveDetection(Response.json({ language: "zh", language_revision: 0 }));
  await detection;
  await api.confirmLanguage("en");
  assert.deepEqual(revisions, [0, 1]);
});
