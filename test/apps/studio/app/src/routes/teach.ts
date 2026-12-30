import { addDays, now, today } from "../clock.ts";
import { activeBookings } from "../repos/bookings.ts";
import { findSession, sessionsBetween, sessionsTaughtBy, type SessionWithType } from "../repos/classes.ts";
import { findUser } from "../repos/users.ts";
import { waitlistFor } from "../repos/waitlist.ts";
import type { Route } from "../router.ts";
import { recordAttendance } from "../services/booking.ts";
import { intParam, readForm, redirect, sendHtml, withFlash, type Ctx } from "../http.ts";
import type { User } from "../store.ts";
import { messagePage } from "../views/layout.ts";
import { renderRoster, renderTeachHome, type TeachRow } from "../views/teach.ts";
import { notFound } from "./public.ts";

function toRow(session: SessionWithType): TeachRow {
  return { session, booked: activeBookings(session.id).length, waiting: waitlistFor(session.id).length };
}

function teachHome(ctx: Ctx): void {
  const user = ctx.user as User;
  const at = now();
  const mine = user.role === "admin" ? sessionsBetween(addDays(today(), -14), addDays(today(), 14)) : sessionsTaughtBy(user.id);
  const upcoming = mine.filter((s) => new Date(s.startsAt) >= at).map(toRow);
  const recent = mine
    .filter((s) => new Date(s.startsAt) < at)
    .slice(-5)
    .reverse()
    .map(toRow);
  sendHtml(ctx.res, 200, renderTeachHome(upcoming, recent, user, ctx.url.searchParams.get("flash")));
}

function canSee(user: User, session: SessionWithType): boolean {
  return user.role === "admin" || session.instructorId === user.id;
}

function roster(ctx: Ctx): void {
  const user = ctx.user as User;
  const id = intParam(ctx.params.id);
  const session = id === null ? undefined : findSession(id);
  if (!session) return notFound(ctx, "We couldn't find that class.");
  if (!canSee(user, session)) return sendHtml(ctx.res, 403, messagePage("Not your class", "Only the class instructor can see this roster.", user));
  const lines = activeBookings(session.id).map((booking) => ({ booking, member: findUser(booking.userId) }));
  const waiting = waitlistFor(session.id).map((w) => findUser(w.userId));
  const canMark = !session.cancelled && new Date(session.startsAt) <= now();
  sendHtml(ctx.res, 200, renderRoster(session, lines, waiting, canMark, user, ctx.url.searchParams.get("flash")));
}

async function attendance(ctx: Ctx): Promise<void> {
  const user = ctx.user as User;
  const id = intParam(ctx.params.id);
  const session = id === null ? undefined : findSession(id);
  if (!session) return notFound(ctx, "We couldn't find that class.");
  if (!canSee(user, session)) return sendHtml(ctx.res, 403, messagePage("Not your class", "Only the class instructor can take attendance.", user));
  const form = await readForm(ctx.req);
  const present = form.getAll("present").map(Number).filter(Number.isInteger);
  // Admins can take attendance for any class, so act as the class's instructor.
  const result = recordAttendance(session.instructorId, session.id, present);
  const back = `/teach/classes/${session.id}`;
  if (!result.ok) return redirect(ctx.res, withFlash(back, result.error));
  redirect(ctx.res, withFlash(back, `Saved: ${result.value} present.`));
}

export const teachRoutes: Route[] = [
  { method: "GET", path: "/teach", roles: ["instructor", "admin"], handler: teachHome },
  { method: "GET", path: "/teach/classes/:id", roles: ["instructor", "admin"], handler: roster },
  { method: "POST", path: "/teach/classes/:id/attendance", roles: ["instructor", "admin"], handler: attendance },
];
