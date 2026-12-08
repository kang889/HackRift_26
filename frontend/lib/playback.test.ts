import assert from "node:assert/strict";
import { test } from "node:test";
import { createPlayback, type Media, type PlaybackState } from "./playback.ts";

function harness() {
  const media: Media = {
    play: async () => {},
    pause: () => {},
    onended: null,
    onerror: null,
    onplaying: null,
    onwaiting: null,
  };
  const timers = new Map<number, () => void>();
  const states: [PlaybackState, boolean][] = [];
  let disposed = 0;
  let created = 0;
  const player = createPlayback({
    create() {
      created++;
      return {
        media,
        dispose() {
          disposed++;
        },
      };
    },
    schedule(callback, ms) {
      timers.set(ms, callback);
      return () => timers.delete(ms);
    },
    change(state, fallback) {
      states.push([state, fallback]);
    },
  });
  return {
    player,
    media,
    timers,
    states,
    counts: () => ({ disposed, created }),
  };
}
test("successful playback has no total-duration deadline; stalls have a separate watchdog", async () => {
  const h = harness();
  await h.player.start(async () => new Blob(["long speech"]));
  assert.equal(h.timers.size, 0);
  assert.deepEqual(h.states.at(-1), ["playing", false]);
  h.media.onwaiting!(new Event("waiting"));
  assert.ok(h.timers.has(15_000));
  h.media.onplaying!(new Event("playing"));
  assert.equal(h.timers.size, 0);
  h.media.onended!(new Event("ended"));
  assert.deepEqual(h.states.at(-1), ["idle", false]);
  assert.equal(h.counts().disposed, 1);
});
test("stopping during a slow fetch aborts it and never plays the late response", async () => {
  const h = harness();
  let resolve!: (blob: Blob) => void;
  let signal!: AbortSignal;
  const pending = h.player.start((s) => {
    signal = s;
    return new Promise((r) => {
      resolve = r;
    });
  });
  h.player.stop();
  assert.ok(signal.aborted);
  resolve(new Blob(["late"]));
  await pending;
  assert.equal(h.counts().created, 0);
  assert.equal(h.timers.size, 0);
});
test("failed primary uses at most one explicitly supplied demo fallback", async () => {
  const h = harness();
  await h.player.start(
    async () => {
      throw Error("primary");
    },
    async () => new Blob(["tone"]),
  );
  await Promise.resolve();
  assert.deepEqual(h.states.at(-1), ["playing", true]);
  h.media.onerror!(new Event("error"));
  assert.deepEqual(h.states.at(-1), ["failed", false]);
  assert.equal(h.counts().created, 1);
});
test("live failure does not manufacture a test tone", async () => {
  const h = harness();
  await h.player.start(async () => {
    throw Error("unavailable");
  });
  assert.deepEqual(h.states.at(-1), ["failed", false]);
  assert.equal(h.counts().created, 0);
});
test("fetch timeout releases the playback lock and ignores late completion", async () => {
  const h = harness();
  let resolve!: (blob: Blob) => void;
  const pending = h.player.start(
    () =>
      new Promise((r) => {
        resolve = r;
      }),
  );
  h.timers.get(170_000)!();
  assert.deepEqual(h.states.at(-1), ["failed", false]);
  resolve(new Blob());
  await pending;
  assert.equal(h.counts().created, 0);
});
