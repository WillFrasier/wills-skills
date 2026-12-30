import { db, nextId, type WaitlistEntry } from "../store.ts";

export function waitlistFor(sessionId: number): WaitlistEntry[] {
  return db()
    .waitlist.filter((w) => w.sessionId === sessionId)
    .sort((a, b) => a.createdAt.localeCompare(b.createdAt));
}

export function waitlistForUser(userId: number): WaitlistEntry[] {
  return db().waitlist.filter((w) => w.userId === userId);
}

/** 1-based place in the queue, or 0 if not waiting. */
export function positionOf(sessionId: number, userId: number): number {
  return waitlistFor(sessionId).findIndex((w) => w.userId === userId) + 1;
}

export function addToWaitlist(sessionId: number, userId: number, createdAt: string): WaitlistEntry {
  const rows = db().waitlist;
  const row: WaitlistEntry = { id: nextId(rows), sessionId, userId, createdAt };
  rows.push(row);
  return row;
}

export function removeFromWaitlist(sessionId: number, userId: number): boolean {
  const rows = db().waitlist;
  const i = rows.findIndex((w) => w.sessionId === sessionId && w.userId === userId);
  if (i === -1) return false;
  rows.splice(i, 1);
  return true;
}

export function clearWaitlist(sessionId: number): void {
  const t = db();
  t.waitlist = t.waitlist.filter((w) => w.sessionId !== sessionId);
}
