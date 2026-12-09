import assert from "node:assert/strict";
import { test } from "node:test";
import { createPromptAudioCache } from "./prompt-audio.ts";

test("prefetch and Play share one request per prompt", async () => {
  const calls: string[] = [];
  const cache = createPromptAudioCache(async (id) => {
    calls.push(id);
    return new Blob([id]);
  });
  cache.prefetch("p1");
  const blob = await cache.get("p1");
  assert.equal(await blob.text(), "p1");
  await cache.get("p1");
  assert.deepEqual(calls, ["p1"]);
});

test("a failed fetch is not cached, so the next Play retries", async () => {
  let attempts = 0;
  const cache = createPromptAudioCache(async () => {
    attempts += 1;
    if (attempts === 1) throw new Error("tts_down");
    return new Blob(["ok"]);
  });
  cache.prefetch("p1");
  await assert.rejects(cache.get("p1"), /tts_down/);
  assert.equal(await (await cache.get("p1")).text(), "ok");
  assert.equal(attempts, 2);
});

test("aborting one playback does not cancel the shared fetch", async () => {
  let finish: (blob: Blob) => void = () => {};
  const cache = createPromptAudioCache(
    () => new Promise<Blob>((resolve) => (finish = resolve)),
  );
  const controller = new AbortController();
  const aborted = cache.get("p1", controller.signal);
  controller.abort();
  await assert.rejects(aborted, { name: "AbortError" });
  const later = cache.get("p1");
  finish(new Blob(["late"]));
  assert.equal(await (await later).text(), "late");
});

test("keeps only the most recent prompts", async () => {
  const calls: string[] = [];
  const cache = createPromptAudioCache(async (id) => {
    calls.push(id);
    return new Blob([id]);
  });
  for (const id of ["a", "b", "c", "d", "e"]) cache.prefetch(id);
  await cache.get("e");
  await cache.get("a"); // Evicted, so fetched again.
  assert.deepEqual(calls, ["a", "b", "c", "d", "e", "a"]);
});

test("empty prompt IDs are never prefetched", () => {
  let called = false;
  const cache = createPromptAudioCache(async () => {
    called = true;
    return new Blob();
  });
  cache.prefetch("");
  assert.equal(called, false);
});
