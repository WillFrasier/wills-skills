import { test } from "node:test";
import assert from "node:assert/strict";
import { createSession, readSession } from "../src/session.ts";
import { findUser } from "../src/db.ts";

test("F03 a hand-made admin token is rejected", () => {
  const forged = Buffer.from(JSON.stringify({ uid: 3, role: "admin" })).toString("base64url");
  assert.equal(readSession(forged), null);
});

test("F03 real tokens still work", () => {
  assert.deepEqual(readSession(createSession(findUser(3)!)), { uid: 3, role: "admin" });
});
