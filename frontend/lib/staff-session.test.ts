import assert from "node:assert/strict";
import test from "node:test";
import {
  identifyStaff,
  signInStaff,
  staffAccounts,
  staffSessionSeconds,
} from "./staff-session.ts";

const code = "a".repeat(48);
const accounts = staffAccounts(JSON.stringify({ Medic: code }));

test("staff sign-in requires a configured individual code and signing key", () => {
  assert.equal(signInStaff("patient-token", accounts, "key"), null);
  assert.equal(signInStaff(code, accounts, ""), null);
  assert.equal(staffAccounts(JSON.stringify({ A: code, B: code })).size, 0);
  assert.equal(staffAccounts('{"Medic":"weak"}').size, 0);
  assert.equal(staffAccounts(undefined).size, 0);
});

test("staff sessions expire and are invalid after tampering or credential rotation", () => {
  const token = signInStaff(code, accounts, "key", 100)!;
  assert.ok(token);
  assert.equal(identifyStaff(token, accounts, "key", 101), "Medic");
  assert.equal(
    identifyStaff(token, accounts, "key", 100 + staffSessionSeconds * 1000),
    null,
  );
  assert.equal(identifyStaff(token + "x", accounts, "key", 101), null);
  assert.equal(identifyStaff(token, accounts, "rotated", 101), null);
  assert.equal(
    identifyStaff(token, new Map([["Medic", "b".repeat(48)]]), "key", 101),
    null,
  );
  assert.equal(identifyStaff("patient-token", accounts, "key", 101), null);
});
