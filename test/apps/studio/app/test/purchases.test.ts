import { beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { freshStudio } from "./helpers.ts";
import { today } from "../src/clock.ts";
import { balance } from "../src/repos/packs.ts";
import { findUser } from "../src/repos/users.ts";
import { buyPack, priceFor } from "../src/services/purchases.ts";

beforeEach(() => freshStudio());

test("buying a pack adds its credits", () => {
  const user = findUser(2)!;
  const result = buyPack(user, 3);
  assert.ok(result.ok);
  assert.equal(result.value.total, 5);
  assert.equal(result.value.expiresOn, "2026-05-08");
  assert.equal(balance(2, today()), 5);
});

test("new members get 10% off their first regular pack", () => {
  const price = priceFor(2, findUser(2)!.joinedOn, 3)!;
  assert.ok(Math.abs(price - 94.05) < 0.001);
});

test("long-standing members pay full price", () => {
  assert.equal(priceFor(1, findUser(1)!.joinedOn, 3), 104.5);
});

test("intro week is once per member", () => {
  const result = buyPack(findUser(2)!, 2);
  assert.equal(result.ok, false);
  assert.ok(buyPack(findUser(1)!, 2).ok);
});

test("unknown pack", () => {
  assert.equal(buyPack(findUser(1)!, 99).ok, false);
});
