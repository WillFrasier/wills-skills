import { afterEach, test } from "node:test";
import assert from "node:assert/strict";
import { addDays, formatDay, now, setNow, today, weekStart } from "../src/clock.ts";

afterEach(() => setNow(null));

test("defaults to the demo week", () => {
  assert.equal(today(), "2026-03-09");
});

test("setNow pins the clock", () => {
  setNow("2026-03-12T18:00:00Z");
  assert.equal(now().toISOString(), "2026-03-12T18:00:00.000Z");
  assert.equal(today(), "2026-03-12");
});

test("weekStart is the Monday", () => {
  assert.equal(weekStart("2026-03-09"), "2026-03-09");
  assert.equal(weekStart("2026-03-15"), "2026-03-09");
  assert.equal(weekStart("2026-03-16"), "2026-03-16");
});

test("addDays crosses month ends", () => {
  assert.equal(addDays("2026-02-27", 3), "2026-03-02");
  assert.equal(addDays("2026-03-01", -1), "2026-02-28");
});

test("formatDay", () => {
  assert.equal(formatDay("2026-03-11"), "Wed 11 Mar");
});
