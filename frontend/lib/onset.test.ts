import assert from "node:assert/strict";
import test from "node:test";
import { rangeFor } from "./onset.ts";

test("minutes since onset map to the Figma ranges", () => {
  assert.equal(rangeFor(5), "Just now (< 15 mins)");
  assert.equal(rangeFor(25), "15 – 60 mins ago");
  assert.equal(rangeFor(90), "1 – 3 hours ago");
  assert.equal(rangeFor(400), "More than 3 hours ago");
  assert.equal(rangeFor(-1), "In the future");
});
