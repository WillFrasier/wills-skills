import { test } from "node:test";
import assert from "node:assert/strict";
import { formatDate } from "../src/dates.ts";

test("F08 dates show the right month", () => {
  assert.equal(formatDate(new Date(2026, 0, 15, 12)), "2026-01-15");
  assert.equal(formatDate(new Date(2026, 11, 31, 12)), "2026-12-31");
});
