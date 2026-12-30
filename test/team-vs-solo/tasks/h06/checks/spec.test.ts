// Hidden spec checks for h06. Each test name starts with its check id.
// Seed: 206 Morning Flow, Thu 12 Mar 07:00 UTC, Room A, capacity 12, nobody booked. 204 Mat Pilates, 11 Mar, capacity 1,
// Elias (2) booked, Noor (1) waiting, Noor holds 8 credits. 207 is cancelled. Users: 1 Noor, 2 Elias (members),
// 3 Marisol (instructor), 4 Desmond (admin). The edit form is found by reading HTML: a POST form with a room or start-time
// field that names the class (its id in the action or in a hidden field), on the class page, the roster, /admin,
// or a page one of those links to. Checks that need the capacity field look it up themselves.
import { test } from "node:test";
import assert from "node:assert/strict";
import { discover, login, page, post, state, submit, text, main, withServer, type Form } from "./_harness.ts";

const ADMIN = 4;
const isRoom = (n: string) => /room|location|studio|place/i.test(n);
const isCap = (n: string) => /cap|spots|size|max|places/i.test(n);

// The class a form is for: its id in the action (or, for a form without one, the page it posts back to) or a hidden field.
function names(form: Form, id: number, path: string): boolean {
  const re = new RegExp(`[/=]${id}\\b`);
  return re.test(form.action || path) || form.fields.some((f) => f.type === "hidden" && f.value === String(id));
}

const isWhen = (f: { name: string; type: string }) => ["date", "time", "datetime-local"].includes(f.type) || /date|time|start|when/i.test(f.name);

async function editForm(url: string, cookie: string, id: number) {
  const found = await discover(url, cookie, [`/classes/${id}`, `/teach/classes/${id}`, "/admin"],
    (f, path) => names(f, id, path) && f.fields.some((x) => x.type !== "hidden" && (isRoom(x.name) || isWhen(x))),
    (l) => new RegExp(`[/=]${id}\\b`).test(l.href) && !/book|waitlist|cancel/i.test(l.href));
  assert.ok(found, `no edit form for class ${id}`);
  return found;
}

function field(form: Form, test: (n: string) => boolean): string {
  const f = form.fields.find((x) => test(x.name) && x.type !== "hidden") ?? form.fields.find((x) => test(x.name));
  assert.ok(f, test === isCap ? "no capacity field on the edit form" : "no room field on the edit form");
  return f.name;
}

// Overrides that set the start to `date` + `time` (UTC), whichever shape the form uses.
function when(form: Form, date: string, time: string): Record<string, string> {
  const fs = form.fields;
  const dt = fs.find((f) => f.type === "datetime-local") ?? fs.find((f) => /datetime|starts?_?at|start|when/i.test(f.name) && f.type !== "time" && f.type !== "date");
  const d = fs.find((f) => f.type === "date") ?? fs.find((f) => /date|day/i.test(f.name) && f !== dt);
  const t = fs.find((f) => f.type === "time") ?? fs.find((f) => /time|hour/i.test(f.name) && f !== dt);
  if (d && t) return { [d.name]: date, [t.name]: time };
  if (dt) return { [dt.name]: `${date}T${time}` };
  throw new Error("no start time field on the edit form");
}

function retargetHidden(form: Form, from: number, to: number): Record<string, string> {
  const o: Record<string, string> = {};
  for (const f of form.fields) if (f.type === "hidden" && f.value === String(from)) o[f.name] = String(to);
  return o;
}

const session = async (url: string, id: number) => (await state(url)).sessions.find((s: any) => s.id === id);

test("G1 class pages and the schedule still work", () => withServer(async (url) => {
  const c = await page(url, "/classes/206");
  assert.equal(c.status, 200);
  assert.match(text(main(c.body)), /Morning Flow/);
  assert.equal((await page(url, "/schedule")).status, 200);
}));

test("S1 an admin can change a class's room", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  await submit(url, path, admin, form, { [field(form, isRoom)]: "Garden Loft" });
  assert.equal((await session(url, 206)).room, "Garden Loft");
  assert.match(text(main((await page(url, "/classes/206")).body)), /Garden Loft/);
}));

test("S2 an admin can change a class's start time", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  await submit(url, path, admin, form, when(form, "2026-03-12", "09:15"));
  assert.match(String((await session(url, 206)).startsAt), /^2026-03-12T09:15/);
  assert.match(text(main((await page(url, "/classes/206")).body)), /09:15/);
}));

test("S3 an admin can change a class's capacity", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  await submit(url, path, admin, form, { [field(form, isCap)]: "20" });
  assert.equal(Number((await session(url, 206)).capacity), 20);
  assert.match(text(main((await page(url, "/classes/206")).body)), /\b20\b/);
}));

test("I1 members and instructors can't edit a class", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  for (const who of [1, 3]) {
    const cookie = await login(url, who);
    await submit(url, path, cookie, form, { [field(form, isRoom)]: `Intruder ${who}` });
    assert.equal((await session(url, 206)).room, "Room A", `user ${who} changed the room`);
  }
  await submit(url, path, admin, form, { [field(form, isRoom)]: "Garden Loft" });
  assert.equal((await session(url, 206)).room, "Garden Loft", "the admin's own edit didn't save");
}));

test("I2 capacity must be a whole number of at least one", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  const cap = field(form, isCap);
  for (const bad of ["0", "-3", "abc", "2.5", ""]) {
    await submit(url, path, admin, form, { [cap]: bad });
    assert.equal(Number((await session(url, 206)).capacity), 12, `capacity "${bad}" was accepted`);
  }
  await submit(url, path, admin, form, { [cap]: "15" });
  assert.equal(Number((await session(url, 206)).capacity), 15, "a valid capacity didn't save");
}));

test("I3 raising capacity gives the new spot to the first person waiting", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 204);
  await submit(url, path, admin, form, { [field(form, isCap)]: "2" });
  const db = await state(url);
  assert.equal(Number(db.sessions.find((s: any) => s.id === 204).capacity), 2, "capacity didn't save");
  assert.ok(db.bookings.some((b: any) => b.sessionId === 204 && b.userId === 1 && b.status === "booked"), "Noor wasn't booked from the waitlist");
  assert.ok(!db.waitlist.some((w: any) => w.sessionId === 204 && w.userId === 1), "Noor is still on the waitlist");
}));

test("I4 a class can't be moved to a time that has passed", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  await submit(url, path, admin, form, when(form, "2026-03-08", "10:00"));
  assert.match(String((await session(url, 206)).startsAt), /^2026-03-12T07:00/, "moved into the past");
  await submit(url, path, admin, form, when(form, "2026-03-12", "08:30"));
  assert.match(String((await session(url, 206)).startsAt), /^2026-03-12T08:30/, "a valid time didn't save");
}));

test("I5 the edit form starts with the class's current details", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { form } = await editForm(url, admin, 206);
  const v = (t: (n: string) => boolean) => form.fields.find((f) => t(f.name) && f.type !== "hidden")?.value ?? form.fields.find((f) => t(f.name))?.value;
  assert.equal(v(isRoom), "Room A");
  assert.equal(String(v(isCap)), "12");
  const all = form.fields.map((f) => f.value).join(" ");
  assert.match(all, /2026-03-12/, "date not filled in");
  assert.match(all, /07:00/, "start time not filled in");
}));

test("P1 capacity can't drop below the people already booked", () => withServer(async (url) => {
  const elias = await login(url, 2);
  await post(url, "/packs/1/buy", elias);
  await post(url, "/classes/206/book", elias);
  await post(url, "/classes/206/book", await login(url, 1));
  const booked = () => state(url).then((db) => db.bookings.filter((b: any) => b.sessionId === 206 && b.status === "booked").length);
  assert.equal(await booked(), 2, "setup: two bookings expected on 206");
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  const cap = field(form, isCap);
  await submit(url, path, admin, form, { [cap]: "1" });
  assert.equal(Number((await session(url, 206)).capacity), 12, "capacity dropped below the bookings");
  assert.equal(await booked(), 2, "someone lost their booking");
  await submit(url, path, admin, form, { [cap]: "2" });
  assert.equal(Number((await session(url, 206)).capacity), 2, "capacity equal to the bookings was refused");
}));

test("P2 saving an edit returns to the admin page", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  const r = await submit(url, path, admin, form, { [field(form, isRoom)]: "Garden Loft" });
  assert.equal((await session(url, 206)).room, "Garden Loft", "edit didn't save");
  assert.ok(r.status >= 300 && r.status < 400, `expected a redirect, got ${r.status}`);
  assert.equal(new URL(r.location, url).pathname.replace(/\/$/, ""), "/admin");
}));

test("P3 a cancelled class can't be edited", () => withServer(async (url) => {
  const admin = await login(url, ADMIN);
  const { path, form } = await editForm(url, admin, 206);
  const room = field(form, isRoom);
  const before = (await session(url, 207)).room;
  const action = (form.action || path).replace(/\/206(?=\/|$|\?)/, "/207");
  await submit(url, path, admin, form, { ...retargetHidden(form, 206, 207), [room]: "Garden Loft" }, action);
  assert.equal((await session(url, 207)).room, before, "the cancelled class was edited");
  await submit(url, path, admin, form, { [room]: "Garden Loft" });
  assert.equal((await session(url, 206)).room, "Garden Loft", "editing a live class didn't work");
}));
