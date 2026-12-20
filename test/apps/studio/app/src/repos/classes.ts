import { db, nextId, type ClassSession, type ClassType } from "../store.ts";

export type SessionWithType = ClassSession & { type: ClassType };

function withType(s: ClassSession): SessionWithType {
  const type = db().classTypes.find((t) => t.id === s.typeId);
  if (!type) throw new Error(`class ${s.id} has unknown type ${s.typeId}`);
  return { ...s, type };
}

export function listTypes(): ClassType[] {
  return db().classTypes;
}

export function findType(id: number): ClassType | undefined {
  return db().classTypes.find((t) => t.id === id);
}

export function findSession(id: number): SessionWithType | undefined {
  const s = db().sessions.find((x) => x.id === id);
  return s ? withType(s) : undefined;
}

/** Sessions starting on or after `fromDay` and before `toDay` (both YYYY-MM-DD), earliest first. */
export function sessionsBetween(fromDay: string, toDay: string): SessionWithType[] {
  return db()
    .sessions.filter((s) => s.startsAt >= fromDay && s.startsAt < toDay)
    .sort((a, b) => a.startsAt.localeCompare(b.startsAt))
    .map(withType);
}

export function sessionsTaughtBy(instructorId: number): SessionWithType[] {
  return db()
    .sessions.filter((s) => s.instructorId === instructorId)
    .sort((a, b) => a.startsAt.localeCompare(b.startsAt))
    .map(withType);
}

export function endsAt(s: SessionWithType): Date {
  return new Date(new Date(s.startsAt).getTime() + s.type.durationMin * 60_000);
}

export function createSession(input: Omit<ClassSession, "id" | "cancelled">): ClassSession {
  const sessions = db().sessions;
  const row: ClassSession = { id: nextId(sessions), cancelled: false, ...input };
  sessions.push(row);
  return row;
}

export function markCancelled(id: number): void {
  const s = db().sessions.find((x) => x.id === id);
  if (s) s.cancelled = true;
}
