import { addDays, today, weekStart } from "../clock.ts";
import { activeBookings } from "../repos/bookings.ts";
import { createSession, findType, listTypes, sessionsBetween } from "../repos/classes.ts";
import { allCredits, balance } from "../repos/packs.ts";
import { findUser, usersWithRole } from "../repos/users.ts";
import { waitlistFor } from "../repos/waitlist.ts";
import type { Route } from "../router.ts";
import { cancelClass } from "../services/booking.ts";
import { intParam, readForm, redirect, sendHtml, withFlash, type Ctx } from "../http.ts";
import type { User } from "../store.ts";
import { renderAdmin, renderNewClass, type AdminStats, type NewClassForm } from "../views/admin.ts";
import { plural } from "../views/format.ts";

function stats(): AdminStats {
  const day = today();
  const start = weekStart(day);
  const week = sessionsBetween(start, addDays(start, 7)).filter((s) => !s.cancelled);
  const booked = week.reduce((n, s) => n + activeBookings(s.id).length, 0);
  const capacity = week.reduce((n, s) => n + s.capacity, 0);
  const month = day.slice(0, 7);
  let revenue = 0;
  for (const c of allCredits()) if (c.purchasedOn.startsWith(month)) revenue += c.pricePaid;
  return {
    members: usersWithRole("member").length,
    bookingsThisWeek: booked,
    revenueThisMonth: revenue,
    fillRate: capacity ? booked / capacity : 0,
  };
}

function dashboard(ctx: Ctx): void {
  const day = today();
  const start = weekStart(day);
  const rows = sessionsBetween(start, addDays(start, 14)).map((session) => ({
    session,
    booked: activeBookings(session.id).length,
    waiting: waitlistFor(session.id).length,
  }));
  const members = usersWithRole("member").map((user) => ({ user, credits: balance(user.id, day) }));
  sendHtml(ctx.res, 200, renderAdmin(stats(), rows, members, ctx.user as User, ctx.url.searchParams.get("flash")));
}

const BLANK: NewClassForm = { typeId: "1", instructorId: "3", date: "", time: "18:00", room: "Room A", capacity: "12" };

function newClass(ctx: Ctx): void {
  sendHtml(ctx.res, 200, renderNewClass(listTypes(), usersWithRole("instructor"), { ...BLANK, date: today() }, ctx.user as User));
}

async function createClass(ctx: Ctx): Promise<void> {
  const form = await readForm(ctx.req);
  const input: NewClassForm = {
    typeId: form.get("typeId") ?? "",
    instructorId: form.get("instructorId") ?? "",
    date: form.get("date") ?? "",
    time: form.get("time") ?? "",
    room: (form.get("room") ?? "").trim(),
    capacity: form.get("capacity") ?? "",
  };
  const again = (error: string) =>
    sendHtml(ctx.res, 400, renderNewClass(listTypes(), usersWithRole("instructor"), input, ctx.user as User, error));

  const type = findType(intParam(input.typeId) ?? -1);
  if (!type) return again("Pick a class type.");
  const instructor = findUser(intParam(input.instructorId) ?? -1);
  if (!instructor || instructor.role !== "instructor") return again("Pick an instructor.");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(input.date) || !/^\d{2}:\d{2}$/.test(input.time)) return again("Enter a date and a start time.");
  if (input.date < today()) return again("That date is in the past.");
  if (!input.room) return again("Enter a room.");

  const session = createSession({
    typeId: type.id,
    instructorId: instructor.id,
    startsAt: `${input.date}T${input.time}:00Z`,
    room: input.room,
    capacity: Number(input.capacity),
  });
  redirect(ctx.res, withFlash(`/classes/${session.id}`, "Class added to the schedule."));
}

function cancel(ctx: Ctx): void {
  const id = intParam(ctx.params.id);
  if (id === null) return redirect(ctx.res, "/admin");
  const result = cancelClass(id);
  const msg = result.ok ? `Class cancelled. ${plural(result.value, "booking")} refunded.` : result.error;
  redirect(ctx.res, withFlash("/admin", msg));
}

export const adminRoutes: Route[] = [
  { method: "GET", path: "/admin", roles: ["admin"], handler: dashboard },
  { method: "GET", path: "/admin/classes/new", roles: ["admin"], handler: newClass },
  { method: "POST", path: "/admin/classes", roles: ["admin"], handler: createClass },
  { method: "POST", path: "/admin/classes/:id/cancel", roles: ["admin"], handler: cancel },
];
