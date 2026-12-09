import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import {
  AdaptiveLanguageCapture,
  pcmWav,
  type LanguageGuess,
} from "./adaptive-language.ts";

const settle = () => new Promise<void>((resolve) => setImmediate(resolve));
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
const confident = { language: "zh", needs_manual_selection: false };
const unsure = { language: "zh", needs_manual_selection: true };
function fixture(detect: (audio: Blob) => Promise<LanguageGuess>) {
  const results: LanguageGuess[] = [];
  const errors: string[] = [];
  const checks: boolean[] = [];
  const capture = new AdaptiveLanguageCapture({
    sampleRate: 16000,
    detect,
    onResult: (result) => results.push(result),
    onError: (code) => errors.push(code),
    onChecking: (value) => checks.push(value),
    onUncertain: () => {},
  });
  return { capture, results, errors, checks };
}
function feed(
  capture: AdaptiveLanguageCapture<LanguageGuess>,
  seconds: number,
  silent = false,
) {
  // Approximate worklet-sized energy frames, independent of wall-clock time.
  for (let n = 0; n < Math.round(seconds * 50); n++) {
    capture.append(
      Float32Array.from({ length: 320 }, (_, i) =>
        silent
          ? 0
          : 0.1 * Math.sin((2 * Math.PI * 220 * (n * 320 + i)) / 16000),
      ),
    );
  }
}

test("PCM WAV is mono 16 kHz and bounded after 48 kHz resampling", async () => {
  const wav = pcmWav(new Float32Array(48000).fill(2), 48000);
  const data = new DataView(await wav.arrayBuffer());
  assert.equal(wav.type, "audio/wav");
  assert.equal(data.getUint32(24, true), 16000);
  assert.equal(data.getUint16(22, true), 1);
  assert.equal(data.getUint32(40, true), 32000);
  assert.equal(data.getInt16(44, true), 32767);
});

test("capture worklet produces bounded mono PCM blocks without forwarding sound", () => {
  const packets: Float32Array[] = [];
  let Processor!: new () => { process: (inputs: Float32Array[][]) => boolean };
  class BaseProcessor {
    port = { postMessage: (block: Float32Array) => packets.push(block) };
  }
  runInNewContext(
    readFileSync(
      new URL("../public/language-capture.js", import.meta.url),
      "utf8",
    ),
    {
      AudioWorkletProcessor: BaseProcessor,
      registerProcessor: (_: string, constructor: typeof Processor) => {
        Processor = constructor;
      },
    },
  );
  const processor = new Processor();
  for (let i = 0; i < 8; i++) {
    assert.equal(
      processor.process([
        [new Float32Array(128).fill(0.2), new Float32Array(128).fill(0.4)],
      ]),
      true,
    );
  }
  assert.equal(packets.length, 1);
  assert.equal(packets[0].length, 1024);
  assert.ok(Math.abs(packets[0][0] - 0.3) < 0.00001);
});

test("leading silence does not trigger a probe; confident short speech stops", async () => {
  const clips: Blob[] = [];
  const f = fixture(async (audio) => {
    clips.push(audio);
    return confident;
  });
  feed(f.capture, 2, true);
  assert.equal(clips.length, 0);
  feed(f.capture, 1.3);
  await settle();
  assert.deepEqual(f.results, [confident]);
  assert.ok(clips[0].size < 50000, "leading silence was trimmed");
  feed(f.capture, 2);
  f.capture.release();
  assert.equal(clips.length, 1);
});

test("uncertainty gathers longer audio, with only one request in flight", async () => {
  const pending = deferred<LanguageGuess>();
  const sizes: number[] = [];
  const f = fixture(async (audio) => {
    sizes.push(audio.size);
    return sizes.length === 1 ? pending.promise : confident;
  });
  feed(f.capture, 1.3);
  feed(f.capture, 1.3);
  assert.equal(sizes.length, 1);
  pending.resolve(unsure);
  await settle();
  assert.equal(sizes.length, 2);
  assert.ok(sizes[1] > sizes[0]);
  assert.deepEqual(f.results, [confident]);
});

test("release during a request reuses its result instead of sending a duplicate", async () => {
  const pending = deferred<LanguageGuess>();
  let calls = 0;
  const f = fixture(async () => {
    calls++;
    return pending.promise;
  });
  feed(f.capture, 1.3);
  f.capture.release();
  pending.resolve(unsure);
  await settle();
  assert.equal(calls, 1);
  assert.deepEqual(f.results, [unsure]);
});

test("cancel ignores a late inference result", async () => {
  const pending = deferred<LanguageGuess>();
  const f = fixture(() => pending.promise);
  feed(f.capture, 1.3);
  f.capture.cancel();
  pending.resolve(confident);
  await settle();
  assert.deepEqual(f.results, []);
  assert.deepEqual(f.errors, []);
});

test("silence, short speech and inference failures remain unresolved", async () => {
  for (const [seconds, silent] of [
    [2, true],
    [0.4, false],
  ] as const) {
    const f = fixture(async () => {
      throw new Error("must not call");
    });
    feed(f.capture, seconds, silent);
    f.capture.release();
    assert.deepEqual(f.errors, ["short"]);
  }
  const f = fixture(async () => {
    throw new Error("private backend details");
  });
  feed(f.capture, 1.3);
  await settle();
  assert.deepEqual(f.errors, ["failed"]);
  assert.equal(f.checks.at(-1), false);
});

test("uncertain capture is capped at three probes and never auto-confirms", async () => {
  let calls = 0;
  const f = fixture(async () => {
    calls++;
    return unsure;
  });
  for (let i = 0; i < 6; i++) {
    feed(f.capture, 1);
    await settle();
  }
  assert.equal(calls, 3);
  assert.deepEqual(f.results, [unsure]);
});

test("DC offset and isolated bumps do not consume the speech budget", () => {
  let calls = 0;
  const f = fixture(async () => {
    calls++;
    return confident;
  });
  for (let n = 0; n < 60; n++) {
    f.capture.append(new Float32Array(320).fill(0.2));
    f.capture.append(
      Float32Array.from(
        { length: 320 },
        (_, i) => 0.2 * Math.sin((2 * Math.PI * i) / 20),
      ),
    );
    f.capture.append(new Float32Array(320));
  }
  f.capture.release();
  assert.equal(calls, 0);
  assert.deepEqual(f.errors, ["short"]);
});

test("a short first probe can collect more speech after a recoverable 422", async () => {
  let calls = 0;
  const f = fixture(async () => {
    if (++calls === 1) throw { status: 422 };
    return confident;
  });
  feed(f.capture, 1.3);
  await settle();
  assert.deepEqual(f.errors, []);
  feed(f.capture, 1.3);
  await settle();
  assert.equal(calls, 2);
  assert.deepEqual(f.results, [confident]);
});

test("release after a failed probe never uploads the same clip again", async () => {
  let calls = 0;
  const f = fixture(async () => {
    calls++;
    throw { status: 422 };
  });
  feed(f.capture, 1.3);
  await settle();
  f.capture.release();
  await settle();
  assert.equal(calls, 1);
  assert.deepEqual(f.errors, ["short"]);
});

test("a subsecond phrase can be tested on release without a fixed 3-second wait", async () => {
  let calls = 0;
  const f = fixture(async () => {
    calls++;
    return confident;
  });
  feed(f.capture, 0.9);
  assert.equal(calls, 0);
  f.capture.release();
  await settle();
  assert.equal(calls, 1);
  assert.deepEqual(f.results, [confident]);
});
