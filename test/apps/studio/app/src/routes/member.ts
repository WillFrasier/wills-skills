import { now, today } from "../clock.ts";
import { bookingsForUser, findBooking } from "../repos/bookings.ts";
import { findSession, type SessionWithType } from "../repos/classes.ts";
import { balance, creditsFor, findPack } from "../repos/packs.ts";
import { updateProfile } from "../repos/users.ts";
import { positionOf, waitlistForUser } from "../repos/waitlist.ts";
import type { Route } from "../router.ts";
import { bookClass, cancelBooking, joinWaitlist, leaveWaitlist } from "../services/booking.ts";
import { buyPack } from "../services/purchases.ts";
import { intParam, readForm, redirect, sendHtml, withFlash, type Ctx } from "../http.ts";
import type { User } from "../store.ts";
import { renderAccount, type AccountData } from "../views/account.ts";
import { money, plural } from "../views/format.ts";
import { notFound } from "./public.ts";

function signedIn(ctx: Ctx): User {
  if (!ctx.user) throw new Error("route needs a signed-in user");
  return ctx.user;
}

function accountData(user: User): AccountData {
  const day = today();
  const at = now();
  const withSession = bookingsForUser(user.id)
    .map((booking) => ({ booking, session: findSession(booking.sessionId) }))
    .filter((x): x is { booking: typeof x.booking; session: SessionWithType } => x.session !== undefined)
    .sort((a, b) => a.session.startsAt.localeCompare(b.session.startsAt));
  return {
    balance: balance(user.id, day),
    upcoming: withSession.filter((x) => x.booking.status === "booked" && new Date(x.session.startsAt) > at),
    past: withSession.filter((x) => new Date(x.session.startsAt) <= at).reverse(),
    waiting: waitlistForUser(user.id).flatMap((w) => {
      const session = findSession(w.sessionId);
      return session ? [{ session, position: positionOf(w.sessionId, user.id) }] : [];
    }),
    credits: creditsFor(user.id).map((credit) => ({ credit, pack: findPack(credit.packId), expired: credit.expiresOn < day })),
  };
}

function account(ctx: Ctx): void {
  const user = signedIn(ctx);
  sendHtml(ctx.res, 200, renderAccount(user, accountData(user), ctx.url.searchParams.get("flash")));
}

async function saveAccount(ctx: Ctx): Promise<void> {
  const user = signedIn(ctx);
  const form = await readForm(ctx.req);
  const name = (form.get("name") ?? "").trim();
  const notes = (form.get("notes") ?? "").trim();
  if (!name || name.length > 80) {
    return sendHtml(ctx.res, 400, renderAccount(user, accountData(user), null, "Please enter a name (up to 80 characters)."));
  }
  updateProfile(user.id, { name, notes });
  redirect(ctx.res, withFlash("/account", "Profile saved."));
}

function book(ctx: Ctx): void {
  const user = signedIn(ctx);
  const id = intParam(ctx.params.id);
  if (id === null) return notFound(ctx);
  const result = bookClass(user.id, id);
  redirect(ctx.res, withFlash(`/classes/${id}`, result.ok ? "You're booked in. See you there!" : result.error));
}

function waitlist(ctx: Ctx): void {
  const user = signedIn(ctx);
  const id = intParam(ctx.params.id);
  if (id === null) return notFound(ctx);
  const result = joinWaitlist(user.id, id);
  redirect(ctx.res, withFlash(`/classes/${id}`, result.ok ? `You're number ${result.value} on the waitlist.` : result.error));
}

function leave(ctx: Ctx): void {
  const user = signedIn(ctx);
  const id = intParam(ctx.params.id);
  if (id === null) return notFound(ctx);
  const result = leaveWaitlist(user.id, id);
  redirect(ctx.res, withFlash(`/classes/${id}`, result.ok ? "You've left the waitlist." : result.error));
}

function cancel(ctx: Ctx): void {
  const user = signedIn(ctx);
  const id = intParam(ctx.params.id);
  const booking = id === null ? undefined : findBooking(id);
  if (!booking) return notFound(ctx, "We couldn't find that booking.");
  const result = cancelBooking(user.id, booking.id);
  if (!result.ok) return redirect(ctx.res, withFlash("/account", result.error));
  const { refunded, late } = result.value;
  const msg = refunded
    ? "Booking cancelled. Your credit is back in your account."
    : late
      ? "Booking cancelled. It was less than 12 hours before class, so the credit is used."
      : "Booking cancelled. The pack that credit came from has expired, so it can't be refunded.";
  redirect(ctx.res, withFlash("/account", msg));
}

function buy(ctx: Ctx): void {
  const user = signedIn(ctx);
  const id = intParam(ctx.params.id);
  if (id === null) return notFound(ctx);
  const result = buyPack(user, id);
  if (!result.ok) return redirect(ctx.res, withFlash("/packs", result.error));
  const c = result.value;
  redirect(ctx.res, withFlash("/account", `Thanks! ${plural(c.total, "credit")} added for ${money(c.pricePaid)}.`));
}

const anyone: User["role"][] = [];

export const memberRoutes: Route[] = [
  { method: "GET", path: "/account", roles: anyone, handler: account },
  { method: "POST", path: "/account", roles: anyone, handler: saveAccount },
  { method: "POST", path: "/classes/:id/book", roles: anyone, handler: book },
  { method: "POST", path: "/classes/:id/waitlist", roles: anyone, handler: waitlist },
  { method: "POST", path: "/classes/:id/waitlist/leave", roles: anyone, handler: leave },
  { method: "POST", path: "/bookings/:id/cancel", roles: anyone, handler: cancel },
  { method: "POST", path: "/packs/:id/buy", roles: anyone, handler: buy },
];
