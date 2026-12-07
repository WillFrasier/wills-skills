import { test } from "node:test";
import assert from "node:assert/strict";
import { deliveryEstimate, isNewRelease } from "../src/dates.ts";

test("delivery skips the weekend", () => {
  const friday = new Date(2026, 11, 4);
  const arrives = deliveryEstimate(friday, 3);
  assert.equal(arrives.getDay(), 3);
  assert.equal(arrives.getDate(), 9);
});

test("recent books count as new releases", () => {
  assert.equal(isNewRelease("2026-11-20"), true);
});

test("old books are not new releases", () => {
  assert.equal(isNewRelease("2020-01-01"), false);
});
