import assert from "node:assert/strict";
import { test } from "node:test";
import { GET, POST } from "../app/api/voice/[...path]/route.ts";
const context = (path: string) => ({
  params: Promise.resolve({ path: path.split("/") }),
});

test("proxy refuses unknown routes and wrong methods before contacting backend", async () => {
  globalThis.fetch = async () => {
    throw new Error("must not forward");
  };
  assert.equal(
    (await GET(new Request("http://test"), context("admin/responses"))).status,
    404,
  );
  assert.equal(
    (await GET(new Request("http://test"), context("sessions"))).status,
    405,
  );
  assert.equal(
    (
      await POST(
        new Request("http://test", { method: "POST" }),
        context("sessions/s"),
      )
    ).status,
    405,
  );
  assert.equal(
    (
      await POST(
        new Request("http://test", { method: "POST" }),
        context("sessions/s/review"),
      )
    ).status,
    405,
  );
});
test("session review is a read-only private proxy route", async () => {
  const previous = process.env.BACKEND_SHARED_SECRET;
  const base = process.env.BACKEND_URL;
  process.env.BACKEND_SHARED_SECRET = "server-only";
  process.env.BACKEND_URL = "http://backend";
  try {
    globalThis.fetch = async (url, init) => {
      assert.equal(url, "http://backend/sessions/s/review");
      const headers = init!.headers as Headers;
      assert.equal(headers.get("authorization"), "Bearer patient");
      assert.equal(headers.get("x-backend-secret"), "server-only");
      return Response.json({ answers: [], status: "active" });
    };
    const response = await GET(
      new Request("http://test", {
        headers: { authorization: "Bearer patient" },
      }),
      context("sessions/s/review"),
    );
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.equal(response.headers.get("x-backend-secret"), null);
  } finally {
    if (previous === undefined) delete process.env.BACKEND_SHARED_SECRET;
    else process.env.BACKEND_SHARED_SECRET = previous;
    if (base === undefined) delete process.env.BACKEND_URL;
    else process.env.BACKEND_URL = base;
  }
});
test("proxy caps streamed uploads even without content-length", async () => {
  let cancelled = false;
  const body = new ReadableStream({
    pull(controller) {
      controller.enqueue(new Uint8Array(1_000_000));
    },
    cancel() {
      cancelled = true;
    },
  });
  const request = new Request("http://test", {
    method: "POST",
    body,
    duplex: "half",
  } as RequestInit);
  const response = await POST(request, context("sessions/s/answers"));
  assert.equal(response.status, 413);
  assert.ok(cancelled);
});
test("proxy attaches server secret and only forwards allowed request headers", async () => {
  const previous = process.env.BACKEND_SHARED_SECRET;
  const base = process.env.BACKEND_URL;
  process.env.BACKEND_SHARED_SECRET = "test-secret";
  process.env.BACKEND_URL = "http://backend";
  try {
    globalThis.fetch = async (url, init) => {
      assert.equal(url, "http://backend/sessions/s");
      const headers = init!.headers as Headers;
      assert.equal(headers.get("x-backend-secret"), "test-secret");
      assert.equal(headers.get("authorization"), "Bearer session");
      assert.equal(headers.get("cookie"), null);
      return Response.json({ status: "active" });
    };
    const response = await GET(
      new Request("http://test", {
        headers: {
          authorization: "Bearer session",
          cookie: "private=1",
          "x-backend-secret": "spoofed",
        },
      }),
      context("sessions/s"),
    );
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("cache-control"), "no-store");
  } finally {
    if (previous === undefined) delete process.env.BACKEND_SHARED_SECRET;
    else process.env.BACKEND_SHARED_SECRET = previous;
    if (base === undefined) delete process.env.BACKEND_URL;
    else process.env.BACKEND_URL = base;
  }
});
