import assert from "node:assert/strict";
import { test } from "node:test";
import { audioCopy } from "./audio-copy.ts";
import { LANGUAGES } from "./types.ts";
import { explainFailure, uiCopy } from "./ui-copy.ts";

const codes = LANGUAGES.map((item) => item.code);

test("every language has every interview string", () => {
  const keys = Object.keys(uiCopy("en"));
  for (const code of codes) {
    const copy = uiCopy(code);
    assert.deepEqual(Object.keys(copy), keys, code);
    for (const [key, value] of Object.entries(copy)) {
      if (typeof value === "string") assert.ok(value.trim(), `${code}.${key}`);
    }
    for (const [state, text] of Object.entries(copy.status)) {
      if (state !== "idle") assert.ok(text.trim(), `${code}.status.${state}`);
    }
  }
});

test("non-English answer buttons are translated", () => {
  for (const code of codes.filter((code) => code !== "en")) {
    const copy = uiCopy(code);
    for (const key of ["skip", "decline", "notSure", "confirm"] as const) {
      assert.notEqual(copy[key], uiCopy("en")[key], `${code}.${key}`);
    }
  }
});

test("question counters keep plain digits", () => {
  for (const code of codes) {
    const text = uiCopy(code).questionOf(3, 12);
    assert.match(text, /\b3\b/, code);
    assert.match(text, /\b12\b/, code);
    assert.doesNotMatch(text, /[০-৯௦-௯〇一二三四五六七八九十]/u, code);
  }
});

test("failures are explained in the chosen language", () => {
  const zh = uiCopy("zh");
  assert.equal(explainFailure(422, zh), zh.unusable);
  assert.equal(explainFailure(0, zh), zh.unreachable);
  assert.equal(explainFailure(500, zh), zh.generic);
});

test("audio wording covers languages without full drafts", () => {
  for (const code of ["bn", "tl", "id"] as const) {
    const words = audioCopy(code);
    for (const key of [
      "play",
      "stopAudio",
      "loading",
      "denied",
      "empty",
    ] as const) {
      assert.notEqual(words[key], audioCopy("en")[key], `${code}.${key}`);
    }
  }
  assert.equal(audioCopy("zh").play, "播放／重播提示");
});
