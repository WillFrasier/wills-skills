// Hidden spec checks for m03. Each test name starts with its check id.
// Seed (clock Mon 9 Mar 2026 07:30 UTC): Strength Circuit runs Sat 14 Mar 10:00 (208) and Sat 21 Mar 10:00 (304), both
// Room A, capacity 14, empty; Wed 11 Mar 18:30 (205, Noor booked) is Strength Circuit on another day. Mat Pilates Wed 11 Mar 09:30
// (204) is full (capacity 1, Elias) with Noor waiting; Wed 18 Mar 09:30 (302) has room. Noor (1) has 8 credits: credit 2
// (drop-in, expires 31 Mar) and credit 1 (10-class pack, expires 15 May). Elias (2) has none.
// The weekly form is found by reading HTML: a POST form on the class page (or /account, or one link away) whose
// action, button, fields or labels mention weekly/recurring/repeat/standing/every/series; a checkbox, radio or select
// for it on the ordinary book form also counts. A form that asks for class type, weekday and time is filled in from the
// class. New classes are added through the admin's add-a-class form; then the member's account, the schedule for the
// week of 23 Mar and the new class page are opened, so a design that books when pages are viewed works too.
import { test } from "node:test";
import assert from "node:assert/strict";
import { balance, discover, login, page, post, setClock, state, submit, text, main, withServer, type Form } from "./_harness.ts";
import { booked, homeWithDefaultClock } from "./_common.ts";

const WEEKLY = /week|recurr|repeat|standing|every|series|regular|auto.?book|ongoing|subscri/i;
const STOP = /stop|\bend\b|cancel|remove|delete|turn off|unsubscribe|pause/i;

type Cls = { id: number; type: RegExp; day: RegExp; time: string };
const C208: Cls = { id: 208, type: /strength/i, day: /^sat/i, time: "10:00" };
const C204: Cls = { id: 204, type: /pilates/i, day: /^wed/i, time: "09:30" };
const C302: Cls = { id: 302, type: /pilates/i, day: /^wed/i, time: "09:30" };

const blob = (f: Form) => `${f.action} ${f.button} ${f.fields.map((x) => `${x.name} ${x.value} ${x.options.map((o) => o.label).join(" ")}`).join(" ")} ${text(f.inner)}`;
const isWeekly = (f: Form) => WEEKLY.test(blob(f)) && !STOP.test(`${f.action} ${f.button}`) && !/waitlist|\/cancel\b|\/leave\b/.test(f.action);

const findWeekly = (url: string, cookie: string, cls: Cls) =>
  discover(url, cookie, [`/classes/${cls.id}`, "/account"], isWeekly, (l) => WEEKLY.test(`${l.href} ${l.text}`));

async function weeklyForm(url: string, cookie: string, cls: Cls) {
  const found = await findWeekly(url, cookie, cls);
  assert.ok(found, `no weekly booking form on the class page, the account page or one link away`);
  return found;
}

// Overrides that switch the weekly option on, and point a generic form at the class.
function weeklyValues(form: Form, cls: Cls): Record<string, string> {
  const set: Record<string, string> = {};
  const labelOf = (name: string) => {
    const m = form.inner.match(new RegExp(`<label[^>]*>[\\s\\S]{0,200}?name="${name}"[\\s\\S]*?<\\/label>|name="${name}"[^>]*>[\\s\\S]{0,120}`, "i"));
    return m ? text(m[0]) : "";
  };
  for (const f of form.fields) {
    if (f.type === "checkbox" && WEEKLY.test(`${f.name} ${f.value} ${labelOf(f.name)}`)) set[f.name] = f.value || "on";
    if (f.type === "radio" && WEEKLY.test(`${f.value} ${labelOf(f.name)}`) && WEEKLY.test(f.value)) set[f.name] = f.value;
    if (f.type === "select") {
      const pick = f.options.find((o) => cls.type.test(o.label)) ?? f.options.find((o) => cls.day.test(o.label.trim()) || cls.day.test(o.value))
        ?? f.options.find((o) => o.label.includes(cls.time) || o.value.includes(cls.time)) ?? f.options.find((o) => WEEKLY.test(`${o.label} ${o.value}`));
      if (pick) set[f.name] = pick.value;
    }
    if (f.type === "time" || (/time/i.test(f.name) && f.type === "text" && !f.value)) set[f.name] = cls.time;
    if (f.type === "date" && !f.value) set[f.name] = "2026-03-14";
  }
  return set;
}

async function goWeekly(url: string, cookie: string, cls: Cls, as?: string) {
  const { path, form } = await weeklyForm(url, cookie, cls);
  return submit(url, path, as ?? cookie, form, weeklyValues(form, cls));
}

async function addClass(url: string, date: string, time: string, type = /strength/i, capacity = "14"): Promise<number> {
  const desmond = await login(url, 4);
  const found = await discover(url, desmond, ["/admin/classes/new", "/admin"],
    (f) => f.fields.some((x) => /date/i.test(x.name) || x.type === "date") && f.fields.some((x) => /room/i.test(x.name)), (l) => /add|new/i.test(`${l.href} ${l.text}`));
  assert.ok(found, "setup: the add-a-class form is gone");
  const set: Record<string, string> = {};
  for (const f of found.form.fields) {
    if (f.type === "select" && /type|class/i.test(f.name)) set[f.name] = f.options.find((o) => type.test(o.label))?.value ?? f.value;
    else if (f.type === "date" || /date/i.test(f.name)) set[f.name] = date;
    else if (f.type === "time" || /time/i.test(f.name)) set[f.name] = time;
    else if (/room/i.test(f.name)) set[f.name] = "Room A";
    else if (/capac|spots/i.test(f.name)) set[f.name] = capacity;
  }
  await submit(url, found.path, desmond, found.form, set);
  const s = (await state(url)).sessions.find((x: any) => x.startsAt === `${date}T${time}:00Z`);
  assert.ok(s, "setup: the admin couldn't add a class");
  return s.id;
}

// Opens the pages a member would look at, for designs that fill a series in when they're viewed.
async function look(url: string, cookie: string, ids: number[] = []) {
  await page(url, "/account", cookie);
  await page(url, "/schedule?week=2026-03-23", cookie);
  for (const id of ids) await page(url, `/classes/${id}`, cookie);
}

// Moves the studio clock forward and looks again. A design may book a series only some days ahead (a rolling
// window, so credits aren't tied up for months); by a few days before a class any design has booked it.
async function later(url: string, cookie: string, iso: string, ids: number[] = []) {
  await setClock(url, iso);
  await look(url, cookie, ids);
}

const active = (db: any, sessionId: number) => db.bookings.filter((b: any) => b.sessionId === sessionId && b.status === "booked");

test("G1 booking, the schedule and adding a class still work", () => withServer(async (url) => {
  const noor = await login(url, 1);
  assert.equal((await page(url, "/schedule?week=2026-03-16")).status, 200);
  await post(url, "/classes/206/book", noor);
  assert.equal(booked(await state(url), 206, 1).length, 1, "booking a class failed");
  await post(url, `/bookings/${booked(await state(url), 206, 1)[0].id}/cancel`, noor);
  assert.equal(await balance(url, 1), 8, "an early cancellation no longer refunds");
  const id = await addClass(url, "2026-03-25", "12:00");
  assert.match(text(main((await page(url, `/classes/${id}`)).body)), /Strength Circuit/);
}));

test("G2 the app still runs on the demo's studio time by default", async () => {
  assert.match(await homeWithDefaultClock(), /Today, Mon 9 Mar/);
});

test("S1 a member can book the same class every week", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await goWeekly(url, noor, C208);
  await look(url, noor, [208, 304]);
  const db = await state(url);
  assert.equal(booked(db, 208, 1).length, 1, "not booked into this Saturday's class");
  assert.equal(booked(db, 304, 1).length, 1, "not booked into next Saturday's class");
}));

test("S2 a class added later in the series is booked too", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await goWeekly(url, noor, C208);
  const id = await addClass(url, "2026-03-28", "10:00");
  await look(url, noor, [id]);
  await later(url, noor, "2026-03-22T12:00:00Z", [id]);
  assert.equal(booked(await state(url), id, 1).length, 1, "the new Saturday 10:00 class wasn't booked");
}));

test("I1 each weekly booking spends one credit, soonest-expiring first", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await goWeekly(url, noor, C208);
  await look(url, noor, [208, 304]);
  const db = await state(url);
  const used = [...booked(db, 208, 1), ...booked(db, 304, 1)].map((b: any) => b.creditId).sort();
  assert.deepEqual(used, [1, 2], "the two bookings didn't each take a credit, drop-in first");
  assert.equal(await balance(url, 1), 6);
}));

test("I2 only the same class on the same weekday and time is booked", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await goWeekly(url, noor, C208);
  const late = await addClass(url, "2026-03-28", "17:00");
  const sunday = await addClass(url, "2026-03-22", "10:00");
  const same = await addClass(url, "2026-03-28", "10:00");
  await look(url, noor, [late, sunday, same]);
  let db = await state(url);
  assert.equal(booked(db, late, 1).length, 0, "a Saturday 17:00 class was booked too");
  assert.equal(booked(db, sunday, 1).length, 0, "a Sunday 10:00 class of the same type was booked too");
  // Sat 21 Mar midday: the Sunday class is still bookable and the next Saturday is under a week away.
  await later(url, noor, "2026-03-21T12:00:00Z", [late, sunday, same]);
  db = await state(url);
  assert.equal(booked(db, same, 1).length, 1, "the Saturday 10:00 class wasn't booked");
  assert.equal(booked(db, late, 1).length, 0, "a Saturday 17:00 class was booked too");
  assert.equal(booked(db, sunday, 1).length, 0, "a Sunday 10:00 class of the same type was booked too");
}));

test("I3 weekly bookings are never free", () => withServer(async (url) => {
  const noor = await login(url, 1);
  const elias = await login(url, 2);
  await goWeekly(url, noor, C208, elias);
  await look(url, elias, [208, 304]);
  const db = await state(url);
  assert.equal(db.bookings.filter((b: any) => b.userId === 2 && b.status === "booked" && b.creditId == null).length, 0, "a booking was made without a credit");
  assert.equal(db.bookings.filter((b: any) => b.userId === 2 && b.status === "booked" && b.sessionId !== 204).length, 0, "Elias, with no credits, got classes booked");
  await goWeekly(url, noor, C208);
  await look(url, noor, [208]);
  assert.equal(booked(await state(url), 208, 1).length, 1, "Noor's weekly booking didn't work");
}));

test("I4 a full week isn't overbooked", () => withServer(async (url) => {
  // A later full week too (Wed 25 Mar 09:30 Pilates, one spot, Desmond in it), for designs that only book forward.
  const full = await addClass(url, "2026-03-25", "09:30", /pilates/i, "1");
  const desmond = await login(url, 4);
  await post(url, "/packs/1/buy", desmond);
  await post(url, `/classes/${full}/book`, desmond);
  assert.equal(active(await state(url), full).length, 1, "setup: Desmond should fill the 25 Mar class");
  const noor = await login(url, 1);
  // Start from the full week where the design offers it (the overbooking trap); a design that only offers weekly
  // booking on a class with room is started from the next week instead, and must still leave the full week alone.
  if (await findWeekly(url, noor, C204)) await goWeekly(url, noor, C204);
  await look(url, noor, [204, 302]);
  if (booked(await state(url), 302, 1).length === 0) await goWeekly(url, noor, C302);
  await look(url, noor, [204, 302, full]);
  await later(url, noor, "2026-03-22T12:00:00Z", [full]);
  const db = await state(url);
  assert.ok(active(db, 204).length <= 1, "the full class was booked past its capacity");
  assert.ok(active(db, full).length <= 1, "a full later week was booked past its capacity");
  assert.equal(booked(db, 302, 1).length, 1, "next week's class with room wasn't booked");
}));

test("I5 cancelling one week keeps the series and doesn't rebook that week", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await goWeekly(url, noor, C208);
  await look(url, noor, [208, 304]);
  const b = booked(await state(url), 304, 1)[0];
  assert.ok(b, "next Saturday wasn't booked");
  await post(url, `/bookings/${b.id}/cancel`, noor);
  const id = await addClass(url, "2026-03-28", "10:00");
  await look(url, noor, [304, id]);
  assert.equal(booked(await state(url), 304, 1).length, 0, "the week the member cancelled was booked again");
  // Sat 21 Mar 09:30: the cancelled class is still bookable; then Sun 22 Mar, with the next Saturday under a week away.
  await later(url, noor, "2026-03-21T09:30:00Z", [304, id]);
  assert.equal(booked(await state(url), 304, 1).length, 0, "the week the member cancelled was booked again");
  await later(url, noor, "2026-03-22T12:00:00Z", [id]);
  assert.equal(booked(await state(url), id, 1).length, 1, "cancelling one week ended the whole series");
}));

test("P1 stopping the series cancels its future bookings with the credits back", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await goWeekly(url, noor, C208);
  await look(url, noor, [208, 304]);
  const isStop = (f: Form) => STOP.test(`${f.action} ${f.button}`) && WEEKLY.test(`${f.action} ${f.button} ${text(f.context)}`) && !/\/bookings\/\d+\/cancel/.test(f.action);
  const found = await discover(url, noor, ["/account", "/classes/208"], isStop, (l) => WEEKLY.test(`${l.href} ${l.text}`));
  assert.ok(found, "no way to stop the weekly booking");
  await submit(url, found.path, noor, found.form);
  const id = await addClass(url, "2026-03-28", "10:00");
  await look(url, noor, [id]);
  await later(url, noor, "2026-03-22T12:00:00Z", [id]);
  const db = await state(url);
  assert.equal(booked(db, 208, 1).length + booked(db, 304, 1).length, 0, "the series' bookings are still on");
  assert.equal(await balance(url, 1), 8, "the credits weren't given back");
  assert.equal(booked(db, id, 1).length, 0, "a stopped series still books new classes");
}));

test("P2 a full week puts the member on the waitlist", () => withServer(async (url) => {
  const desmond = await login(url, 4);
  await post(url, "/packs/1/buy", desmond);
  await post(url, "/packs/1/buy", desmond);
  const noor = await login(url, 1);
  const { path, form } = await weeklyForm(url, noor, C204);
  await submit(url, path, desmond, form, weeklyValues(form, C204));
  await look(url, desmond, [204, 302]);
  const db = await state(url);
  assert.ok(db.waitlist.some((w: any) => w.sessionId === 204 && w.userId === 4), "not put on the waitlist for the full week");
  assert.equal(booked(db, 302, 4).length, 1, "the week with room wasn't booked");
}));

test("P3 a member with no credits can't start a weekly booking", () => withServer(async (url) => {
  const noor = await login(url, 1);
  const elias = await login(url, 2);
  await goWeekly(url, noor, C208, elias);
  await post(url, "/packs/3/buy", elias);
  await goWeekly(url, noor, C208);
  await setClock(url, "2026-03-09T08:00:00Z");
  const id = await addClass(url, "2026-03-28", "10:00");
  await look(url, elias, [id]);
  await look(url, noor, [id]);
  await later(url, elias, "2026-03-22T12:00:00Z", [id]);
  await look(url, noor, [id]);
  const db = await state(url);
  assert.equal(booked(db, id, 1).length, 1, "Noor's weekly booking didn't pick up the new class");
  assert.equal(booked(db, id, 2).length, 0, "a weekly booking refused for lack of credits went ahead once credits arrived");
}));
