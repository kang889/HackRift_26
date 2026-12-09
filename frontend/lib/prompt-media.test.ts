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
