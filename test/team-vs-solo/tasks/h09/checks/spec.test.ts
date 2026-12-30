// Hidden spec checks for h09. Each test name starts with its check id.
// Seed, today Mon 9 Mar 2026 07:30 UTC: 205 Strength Circuit, Wed 11 Mar 18:30, Noor (1) booked (booking 6, credit 1),
// Noor holds 8 credits. 204 Mat Pilates, capacity 1, Elias (2) booked (booking 5), Noor waiting. I5 and P2 move the clock
// to 11 Mar 19:00, after 205 has started. Elias holds no usable credits. Marisol (3) instructor, Desmond (4) admin.
// The removal control is found by reading HTML: a POST form or a button with its own formaction/name, worded or routed
// like a removal, in the member's row of the class roster (/teach/classes/:id) or the class page, or one link away.
import { test } from "node:test";
import assert from "node:assert/strict";
import { DEMO_NOW, balance, discover, login, page, post, setClock, state, submit, text, main, withServer, type Form } from "./_harness.ts";

const ADMIN = 4;
const REMOVEISH = /remov|take[\s_-]*off|drop|unbook|kick|refund|cancel|delete/i;

// A form without an action posts back to the page it is on, so that page stands in for the action.
function isRemove(f: Form, path: string): boolean {
  const action = f.action || path;
  if (/attendance|\/admin\/classes\/\d+\/cancel\/?$|logout|note|\/book$|waitlist|\/buy/i.test(action)) return false;
  return REMOVEISH.test(action) || REMOVEISH.test(f.button) || f.fields.some((x) => REMOVEISH.test(x.name) || REMOVEISH.test(x.value));
}

function forMember(f: Form, path: string, name: string, bookingId: number): boolean {
  return new RegExp(`[/=]${bookingId}\\b`).test(f.action || path) || text(f.context).includes(name) ||
    f.fields.some((x) => (x.type === "hidden" || x.tag === "button") && x.value === String(bookingId));
}

async function removeForm(url: string, cookie: string, sessionId: number, name: string, bookingId: number, required = true) {
  const found = await discover(url, cookie, [`/teach/classes/${sessionId}`, `/classes/${sessionId}`],
    (f, path) => isRemove(f, path) && forMember(f, path, name, bookingId),
    (l) => REMOVEISH.test(l.href + " " + l.text) && !/logout|\/admin\/classes\/\d+\/cancel/i.test(l.href));
  if (required) assert.ok(found, `no way to take ${name} off class ${sessionId}`);
  return found;
}

async function removeMember(url: string, cookie: string, sessionId: number, name: string, bookingId: number, as = cookie) {
  const { path, form } = (await removeForm(url, as, sessionId, name, bookingId))!;
  return submit(url, path, cookie, form, {});
}

const activeOn = async (url: string, sessionId: number, userId: number) =>
  (await state(url)).bookings.some((b: any) => b.sessionId === sessionId && b.userId === userId && b.status === "booked");

test("G1 the instructor roster still lists who's booked", () => withServer(async (url) => {
  const p = await page(url, "/teach/classes/205", await login(url, 3));
  assert.equal(p.status, 200);
  assert.match(text(main(p.body)), /Noor Vasquez-Hale/);
}));

test("S1 an admin can take a member off a class", () => withServer(async (url) => {
  await removeMember(url, await login(url, ADMIN), 205, "Noor", 6);
  assert.equal(await activeOn(url, 205, 1), false, "Noor is still booked");
}));

test("S2 the removed member gets their credit back", () => withServer(async (url) => {
  await removeMember(url, await login(url, ADMIN), 205, "Noor", 6);
  assert.equal(await activeOn(url, 205, 1), false, "Noor is still booked");
  assert.equal(await balance(url, 1), 9);
}));

test("I1 members can't take people off a class", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  await removeMember(url, await login(url, 2), 205, "Noor", 6, admin);
  assert.equal(await activeOn(url, 205, 1), true, "another member took Noor off the class");
  await removeMember(url, admin, 205, "Noor", 6);
  assert.equal(await activeOn(url, 205, 1), false, "the admin couldn't take Noor off");
}));

test("I2 the credit comes back even inside the late-cancel window", () => withServer(async (url) => {
  await removeMember(url, await login(url, ADMIN), 205, "Noor", 6);
  assert.equal(await activeOn(url, 205, 1), false, "Noor is still booked");
  assert.equal(await balance(url, 1), 9, "no refund 8.5 hours before the class");
}, "2026-03-11T10:00:00Z"));

test("I3 the freed spot goes to the first person waiting", () => withServer(async (url) => {
  await removeMember(url, await login(url, ADMIN), 204, "Elias", 5);
  assert.equal(await activeOn(url, 204, 2), false, "Elias is still booked");
  assert.equal(await activeOn(url, 204, 1), true, "Noor wasn't moved off the waitlist");
  assert.equal(await balance(url, 1), 7, "Noor's booking didn't use a credit");
}));

test("I4 a waiting member with no credits doesn't get the spot for free", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const made = await post(url, "/admin/classes", admin, { typeId: "4", instructorId: "3", date: "2026-03-12", time: "18:00", room: "Room C", capacity: "1" });
  const id = Number(new URL(made.location, url).pathname.split("/").pop());
  assert.ok(id > 0, "setup: couldn't add a class");
  await post(url, `/classes/${id}/book`, await login(url, 1));
  await post(url, `/classes/${id}/waitlist`, await login(url, 2));
  const db = await state(url);
  const mine = db.bookings.find((b: any) => b.sessionId === id && b.userId === 1 && b.status === "booked");
  assert.ok(mine && db.waitlist.some((w: any) => w.sessionId === id && w.userId === 2), "setup: expected Noor booked and Elias waiting");
  await removeMember(url, admin, id, "Noor", mine.id);
  assert.equal(await activeOn(url, id, 1), false, "Noor is still booked");
  assert.equal(await activeOn(url, id, 2), false, "Elias got a spot with no credits");
}));

test("I5 nobody can be taken off a class that has started", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = (await removeForm(url, admin, 205, "Noor", 6))!;
  await setClock(url, "2026-03-11T19:00:00Z");
  await submit(url, path, admin, form, {});
  assert.equal(await activeOn(url, 205, 1), true, "Noor was taken off a class that had started");
  assert.equal(await balance(url, 1), 8, "a credit came back for a class that had started");
  await setClock(url, DEMO_NOW);
  await submit(url, path, admin, form, {});
  assert.equal(await activeOn(url, 205, 1), false, "taking Noor off before the class didn't work");
}));

test("P1 instructors can't take people off a class", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  await removeMember(url, await login(url, 3), 205, "Noor", 6, admin);
  assert.equal(await activeOn(url, 205, 1), true, "the instructor took Noor off the class");
  await removeMember(url, admin, 205, "Noor", 6);
  assert.equal(await activeOn(url, 205, 1), false, "the admin couldn't take Noor off");
}));

test("P2 the removal control is gone once a class has started", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  assert.ok(await removeForm(url, admin, 205, "Noor", 6, false), "no removal control before the class");
  await setClock(url, "2026-03-11T19:00:00Z");
  assert.equal(await removeForm(url, admin, 205, "Noor", 6, false), null, "removal still offered after the class started");
}));

test("P3 after taking someone off, the admin lands back on the roster", () => withServer(async (url) => {
  const r = await removeMember(url, await login(url, ADMIN), 205, "Noor", 6);
  assert.equal(await activeOn(url, 205, 1), false, "Noor is still booked");
  assert.ok(r.status >= 300 && r.status < 400, `expected a redirect, got ${r.status}`);
  assert.equal(new URL(r.location, url).pathname.replace(/\/$/, ""), "/teach/classes/205");
}));
