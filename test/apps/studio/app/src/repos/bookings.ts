import { db, nextId, type Booking, type BookingStatus } from "../store.ts";

export function findBooking(id: number): Booking | undefined {
  return db().bookings.find((b) => b.id === id);
}

/** Bookings that hold a spot: booked, or already checked in. */
export function activeBookings(sessionId: number): Booking[] {
  return db().bookings.filter((b) => b.sessionId === sessionId && b.status !== "cancelled");
}

export function spotsTaken(sessionId: number): number {
  return activeBookings(sessionId).length;
}

export function bookingsForUser(userId: number): Booking[] {
  return db().bookings.filter((b) => b.userId === userId);
}

export function findActiveBooking(sessionId: number, userId: number): Booking | undefined {
  return activeBookings(sessionId).find((b) => b.userId === userId);
}

export function insertBooking(sessionId: number, userId: number, creditId: number | null, createdAt: string): Booking {
  const rows = db().bookings;
  const row: Booking = { id: nextId(rows), sessionId, userId, status: "booked", creditId, createdAt };
  rows.push(row);
  return row;
}

export function setStatus(id: number, status: BookingStatus): void {
  const b = findBooking(id);
  if (b) b.status = status;
}
