import { readFile } from "node:fs/promises";
import path from "node:path";
import { clearedCookie, sessionCookie, signIn, signOut, tokenOf } from "../auth.ts";
import { addDays, now, today, weekStart } from "../clock.ts";
import { findActiveBooking } from "../repos/bookings.ts";
import { findSession, sessionsBetween, sessionsTaughtBy, type SessionWithType } from "../repos/classes.ts";
import { balance, listPacks } from "../repos/packs.ts";
import { findUser } from "../repos/users.ts";
import { positionOf } from "../repos/waitlist.ts";
import type { Route } from "../router.ts";
import { availability } from "../services/booking.ts";
import { priceFor } from "../services/purchases.ts";
import { creditsFor } from "../repos/packs.ts";
import { intParam, redirect, sendHtml, sendText, type Ctx } from "../http.ts";
import type { User } from "../store.ts";
import { renderClass, renderInstructor } from "../views/classes.ts";
import { messagePage } from "../views/layout.ts";
import { renderPacks } from "../views/packs.ts";
import { renderHome, renderSchedule, type ScheduleRow } from "../views/schedule.ts";

const PUBLIC_DIR = path.resolve(import.meta.dirname, "../../public");
const STATIC_TYPES: Record<string, string> = { ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml" };

function toRow(session: SessionWithType, user: User | null): ScheduleRow {
  return {
    session,
    avail: availability(session),
    instructor: findUser(session.instructorId)?.name ?? "TBC",
    mine: user ? Boolean(findActiveBooking(session.id, user.id)) : false,
  };
}

export function notFound(ctx: Ctx, what = "That page doesn't exist."): void {
  sendHtml(ctx.res, 404, messagePage("Not found", what, ctx.user));
}

function home(ctx: Ctx): void {
  const day = today();
  const rest = sessionsBetween(day, addDays(day, 1)).filter((s) => new Date(s.startsAt) >= now());
  const credits = ctx.user ? balance(ctx.user.id, day) : null;
  sendHtml(ctx.res, 200, renderHome(day, rest.map((s) => toRow(s, ctx.user)), ctx.user, credits));
}

function schedule(ctx: Ctx): void {
  const asked = ctx.url.searchParams.get("week");
  const start = weekStart(asked && /^\d{4}-\d{2}-\d{2}$/.test(asked) ? asked : today());
  const rows = sessionsBetween(start, addDays(start, 7)).map((s) => toRow(s, ctx.user));
  sendHtml(ctx.res, 200, renderSchedule(start, rows, ctx.user, ctx.url.searchParams.get("flash")));
}

function classPage(ctx: Ctx): void {
  const id = intParam(ctx.params.id);
  const session = id === null ? undefined : findSession(id);
  if (!session) return notFound(ctx, "We couldn't find that class.");
  const user = ctx.user;
  sendHtml(
    ctx.res,
    200,
    renderClass(
      {
        session,
        instructor: findUser(session.instructorId),
        avail: availability(session),
        myBooking: user ? findActiveBooking(session.id, user.id) : undefined,
        waitPosition: user ? positionOf(session.id, user.id) : 0,
        credits: user ? balance(user.id, today()) : null,
      },
      user,
      ctx.url.searchParams.get("flash"),
    ),
  );
}

function instructorPage(ctx: Ctx): void {
  const id = intParam(ctx.params.id);
  const instructor = id === null ? undefined : findUser(id);
  if (!instructor || instructor.role !== "instructor") return notFound(ctx, "We couldn't find that instructor.");
  const upcoming = sessionsTaughtBy(instructor.id).filter((s) => !s.cancelled && new Date(s.startsAt) >= now());
  sendHtml(ctx.res, 200, renderInstructor(instructor, upcoming, ctx.user));
}

function packs(ctx: Ctx): void {
  const user = ctx.user;
  const offers = listPacks().map((pack) => ({
    pack,
    price: user ? (priceFor(user.id, user.joinedOn, pack.id) ?? pack.price) : pack.price,
    available: !(pack.introOnly && user && creditsFor(user.id).some((c) => c.packId === pack.id)),
  }));
  sendHtml(ctx.res, 200, renderPacks(offers, user, ctx.url.searchParams.get("flash")));
}

function login(ctx: Ctx): void {
  const user = findUser(intParam(ctx.url.searchParams.get("as")) ?? -1);
  if (!user) return sendHtml(ctx.res, 400, messagePage("Sign in", "Unknown demo user.", null));
  const next = ctx.url.searchParams.get("next");
  const target = next && /^\/(?![/\\])/.test(next) ? next : "/";
  redirect(ctx.res, target, sessionCookie(signIn(user.id)));
}

function logout(ctx: Ctx): void {
  signOut(tokenOf(ctx.req));
  redirect(ctx.res, "/", clearedCookie());
}

async function staticFile(ctx: Ctx): Promise<void> {
  const name = path.basename(ctx.params.file);
  const type = STATIC_TYPES[path.extname(name)];
  if (!type) return sendText(ctx.res, 404, "Not found");
  try {
    sendText(ctx.res, 200, await readFile(path.join(PUBLIC_DIR, name)), type);
  } catch {
    sendText(ctx.res, 404, "Not found");
  }
}

export const publicRoutes: Route[] = [
  { method: "GET", path: "/", handler: home },
  { method: "GET", path: "/schedule", handler: schedule },
  { method: "GET", path: "/classes/:id", handler: classPage },
  { method: "GET", path: "/instructors/:id", handler: instructorPage },
  { method: "GET", path: "/packs", handler: packs },
  { method: "GET", path: "/login", handler: login },
  { method: "POST", path: "/logout", handler: logout },
  { method: "GET", path: "/static/:file", handler: staticFile },
  { method: "GET", path: "/healthz", handler: (ctx) => sendText(ctx.res, 200, "ok") },
];
