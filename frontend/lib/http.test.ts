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
