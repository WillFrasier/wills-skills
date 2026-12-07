import { test } from "node:test";
import assert from "node:assert/strict";
import { createSession, parseCookies, readSession } from "../src/session.ts";
import { findUser } from "../src/db.ts";

test("a session token round-trips", () => {
  const token = createSession(findUser(1)!);
  assert.deepEqual(readSession(token), { uid: 1, role: "customer" });
});

test("garbage tokens are rejected", () => {
  assert.equal(readSession("not-a-token"), null);
  assert.equal(readSession(undefined), null);
});

test("cookies are parsed", () => {
  assert.deepEqual(parseCookies("a=1; b=two"), { a: "1", b: "two" });
});
