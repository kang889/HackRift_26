import assert from "node:assert/strict";
import { test } from "node:test";
import { createPromptMedia } from "./prompt-media.ts";

test("cancelling a prompt during audio decoding never starts its audio", async () => {
  let finishDecode!: (buffer: AudioBuffer) => void;
  let startDecode!: () => void;
  const decoding = new Promise<void>((resolve) => {
    startDecode = resolve;
  });
  const context = {
    state: "running",
    decodeAudioData: () => {
      startDecode();
      return new Promise<AudioBuffer>((resolve) => {
        finishDecode = resolve;
      });
    },
    createBufferSource: () => assert.fail("Cancelled audio must not start"),
  } as unknown as AudioContext;
  const prompt = createPromptMedia(new Blob(["audio"]), context, () => {});
  const playing = prompt.media.play();
  await decoding;
  prompt.dispose();
  finishDecode({} as AudioBuffer);
  await playing;
});

test("a context Safari suspended after recording is resumed before playing", async () => {
  let started = false;
  let state = "suspended";
  const context = {
    get state() {
      return state;
    },
    destination: {},
    resume() {
      state = "running";
      return Promise.resolve();
    },
    decodeAudioData: async () => ({}) as AudioBuffer,
    createBufferSource: () => ({
      connect() {},
      disconnect() {},
      start() {
        started = true;
      },
      stop() {},
    }),
    createAnalyser: () => {
      throw new Error("meter unavailable");
    },
  } as unknown as AudioContext;
  const prompt = createPromptMedia(new Blob(["audio"]), context, () => {});
  await prompt.media.play();
  assert.equal(started, true);
  prompt.dispose();
});

test("a context that never resumes falls back to the audio element", async () => {
  const context = {
    state: "interrupted",
    resume: () => new Promise<void>(() => {}),
    decodeAudioData: () => assert.fail("must not decode while interrupted"),
  } as unknown as AudioContext;
  const played: string[] = [];
  const original = globalThis.Audio;
  const createObjectURL = URL.createObjectURL;
  const revokeObjectURL = URL.revokeObjectURL;
  URL.createObjectURL = () => "blob:prompt";
  URL.revokeObjectURL = () => {};
  globalThis.Audio = class {
    src: string;
    constructor(src: string) {
      this.src = src;
    }
    play() {
      played.push(this.src);
      return Promise.resolve();
    }
    pause() {}
    removeAttribute() {}
    load() {}
  } as unknown as typeof Audio;
  try {
    const prompt = createPromptMedia(new Blob(["audio"]), context, () => {});
    await prompt.media.play();
    assert.deepEqual(played, ["blob:prompt"]);
    prompt.dispose();
  } finally {
    globalThis.Audio = original;
    URL.createObjectURL = createObjectURL;
    URL.revokeObjectURL = revokeObjectURL;
  }
});
