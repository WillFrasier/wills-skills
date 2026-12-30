import { hoursBetween, now, today } from "../clock.ts";
import { findSession, markCancelled, type SessionWithType } from "../repos/classes.ts";
import { activeBookings, findActiveBooking, findBooking, insertBooking, setStatus, spotsTaken } from "../repos/bookings.ts";
import { refundCredit, spendCredit } from "../repos/packs.ts";
import { addToWaitlist, clearWaitlist, positionOf, removeFromWaitlist, waitlistFor } from "../repos/waitlist.ts";
import type { Booking } from "../store.ts";
import { fail, ok, type Result } from "./result.ts";

/** Cancelling closer to the start than this keeps the credit. */
export const LATE_CANCEL_HOURS = 12;

/** Booking closes this many minutes before the class starts. */
export const BOOKING_CUTOFF_MIN = 15;

export type Availability = {
  taken: number;
  left: number;
  full: boolean;
  waiting: number;
  bookable: boolean;
  reason?: string;
};

export function availability(s: SessionWithType): Availability {
  const taken = spotsTaken(s.id);
  const left = Math.max(0, s.capacity - taken);
  const waiting = waitlistFor(s.id).length;
  const minutesToStart = hoursBetween(now(), new Date(s.startsAt)) * 60;
  let reason: string | undefined;
  if (s.cancelled) reason = "This class has been cancelled.";
  else if (minutesToStart < BOOKING_CUTOFF_MIN) reason = "Booking for this class has closed.";
  return { taken, left, full: left === 0, waiting, bookable: !reason, reason };
}

export function bookClass(userId: number, sessionId: number): Result<Booking> {
  const session = findSession(sessionId);
  if (!session) return fail("That class doesn't exist.");
  const avail = availability(session);
  if (!avail.bookable) return fail(avail.reason ?? "This class can't be booked.");
  if (findActiveBooking(sessionId, userId)) return fail("You're already booked into this class.");
  if (avail.full) return fail("This class is full. You can join the waitlist.");

  const credit = spendCredit(userId, today());
  if (!credit) return fail("You don't have any class credits left. Buy a pack to book.");

  removeFromWaitlist(sessionId, userId);
  return ok(insertBooking(sessionId, userId, credit.id, now().toISOString()));
}

export function joinWaitlist(userId: number, sessionId: number): Result<number> {
  const session = findSession(sessionId);
  if (!session) return fail("That class doesn't exist.");
  const avail = availability(session);
  if (!avail.bookable) return fail(avail.reason ?? "This class can't be booked.");
  if (!avail.full) return fail("There are still spots left, so you can book straight away.");
  if (findActiveBooking(sessionId, userId)) return fail("You're already booked into this class.");
  if (positionOf(sessionId, userId) > 0) return fail("You're already on the waitlist.");
  addToWaitlist(sessionId, userId, now().toISOString());
  return ok(positionOf(sessionId, userId));
}

export function leaveWaitlist(userId: number, sessionId: number): Result {
  return removeFromWaitlist(sessionId, userId) ? ok(undefined) : fail("You're not on that waitlist.");
}

export type CancelOutcome = { refunded: boolean; late: boolean; promotedUserId: number | null };

export function cancelBooking(userId: number, bookingId: number): Result<CancelOutcome> {
  const booking = findBooking(bookingId);
  if (!booking || booking.status !== "booked") return fail("That booking can't be cancelled.");
  const session = findSession(booking.sessionId);
  if (!session) return fail("That class doesn't exist.");

  const hoursLeft = hoursBetween(now(), new Date(session.startsAt));
  if (hoursLeft <= 0) return fail("This class has already started.");

  setStatus(booking.id, "cancelled");
  const late = hoursLeft < LATE_CANCEL_HOURS;
  const refunded = !late && refundCredit(booking.creditId, today());

  const promotedUserId = promoteFromWaitlist(session.id);
  return ok({ refunded, late, promotedUserId });
}

/** Moves the first person on the waitlist into a free spot. */
export function promoteFromWaitlist(sessionId: number): number | null {
  const session = findSession(sessionId);
  if (!session || session.cancelled) return null;
  if (spotsTaken(sessionId) >= session.capacity) return null;
  const next = waitlistFor(sessionId)[0];
  if (!next) return null;
  const credit = spendCredit(next.userId, today());
  removeFromWaitlist(sessionId, next.userId);
  insertBooking(sessionId, next.userId, credit ? credit.id : null, now().toISOString());
  return next.userId;
}

/** Studio cancels the whole class: everyone gets their credit back. */
export function cancelClass(sessionId: number): Result<number> {
  const session = findSession(sessionId);
  if (!session) return fail("That class doesn't exist.");
  if (session.cancelled) return fail("This class is already cancelled.");
  markCancelled(sessionId);
  const affected = activeBookings(sessionId).filter((b) => b.status === "booked");
  for (const b of affected) {
    setStatus(b.id, "cancelled");
    refundCredit(b.creditId, today());
  }
  clearWaitlist(sessionId);
  return ok(affected.length);
}

export function recordAttendance(instructorId: number, sessionId: number, presentUserIds: number[]): Result<number> {
  const session = findSession(sessionId);
  if (!session) return fail("That class doesn't exist.");
  if (session.instructorId !== instructorId) return fail("You don't teach this class.");
  if (new Date(session.startsAt) > now()) return fail("You can take attendance once the class has started.");
  const present = new Set(presentUserIds);
  let count = 0;
  for (const b of activeBookings(sessionId)) {
    setStatus(b.id, present.has(b.userId) ? "attended" : "no_show");
    if (present.has(b.userId)) count++;
  }
  return ok(count);
}
