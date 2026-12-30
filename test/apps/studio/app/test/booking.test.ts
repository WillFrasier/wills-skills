import { beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { freshStudio } from "./helpers.ts";
import { setNow, today } from "../src/clock.ts";
import { findSession } from "../src/repos/classes.ts";
import { findActiveBooking, findBooking, spotsTaken } from "../src/repos/bookings.ts";
import { balance } from "../src/repos/packs.ts";
import { positionOf } from "../src/repos/waitlist.ts";
import { availability, bookClass, cancelBooking, cancelClass, joinWaitlist, recordAttendance } from "../src/services/booking.ts";

beforeEach(() => freshStudio());

test("booking spends one credit and takes a spot", () => {
  const before = balance(1, today());
  const result = bookClass(1, 206);
  assert.ok(result.ok);
  assert.equal(balance(1, today()), before - 1);
  assert.equal(spotsTaken(206), 1);
});

test("booking uses the credit that expires first", () => {
  const result = bookClass(1, 206);
  assert.ok(result.ok);
  assert.equal(result.value.creditId, 2);
});

test("cannot book twice", () => {
  assert.ok(bookClass(1, 206).ok);
  const again = bookClass(1, 206);
  assert.equal(again.ok, false);
});

test("cannot book without credits", () => {
  const result = bookClass(2, 206);
  assert.equal(result.ok, false);
  if (!result.ok) assert.match(result.error, /credits/);
});

test("cannot book a full class", () => {
  const result = bookClass(1, 204);
  assert.equal(result.ok, false);
  if (!result.ok) assert.match(result.error, /full/);
});

test("cannot book a cancelled class or one about to start", () => {
  assert.equal(bookClass(1, 207).ok, false);
  setNow("2026-03-09T07:50:00Z");
  assert.equal(bookClass(1, 201).ok, false);
});

test("waitlist only for full classes, one entry each", () => {
  assert.equal(joinWaitlist(1, 206).ok, false);
  const again = joinWaitlist(1, 204);
  assert.equal(again.ok, false);
  if (!again.ok) assert.match(again.error, /already/);
});

test("early cancellation refunds the credit", () => {
  const before = balance(1, today());
  const result = cancelBooking(1, 6);
  assert.ok(result.ok);
  assert.equal(result.value.refunded, true);
  assert.equal(balance(1, today()), before + 1);
  assert.equal(findBooking(6)?.status, "cancelled");
});

test("late cancellation keeps the credit", () => {
  setNow("2026-03-11T10:00:00Z");
  const before = balance(1, today());
  const result = cancelBooking(1, 6);
  assert.ok(result.ok);
  assert.equal(result.value.refunded, false);
  assert.equal(balance(1, today()), before);
});

test("a freed spot goes to the first person waiting", () => {
  const result = cancelBooking(2, 5);
  assert.ok(result.ok);
  assert.equal(result.value.promotedUserId, 1);
  assert.ok(findActiveBooking(204, 1));
  assert.equal(positionOf(204, 1), 0);
});

test("cancelling a class refunds everyone and clears the waitlist", () => {
  const result = cancelClass(204);
  assert.ok(result.ok);
  assert.equal(result.value, 1);
  assert.equal(findSession(204)?.cancelled, true);
  assert.equal(positionOf(204, 1), 0);
  assert.equal(availability(findSession(204)!).bookable, false);
});

test("attendance needs the class to have started", () => {
  assert.equal(recordAttendance(3, 205, [1]).ok, false);
  setNow("2026-03-11T18:40:00Z");
  const result = recordAttendance(3, 205, [1]);
  assert.ok(result.ok);
  assert.equal(findBooking(6)?.status, "attended");
});

test("only the class's instructor takes attendance", () => {
  setNow("2026-03-11T18:40:00Z");
  assert.equal(recordAttendance(4, 205, [1]).ok, false);
});

test("members already booked can't join the waitlist", () => {
  const result = joinWaitlist(2, 204);
  assert.equal(result.ok, false);
});

test("no refund into a pack that has expired", () => {
  const result = cancelBooking(2, 5);
  assert.ok(result.ok);
  assert.equal(result.value.refunded, false);
  assert.equal(result.value.late, false);
  assert.equal(balance(2, today()), 0);
});
