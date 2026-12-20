// Hidden spec checks for h07. Each test name starts with its check id.
// Seed: Marisol (3) teaches every class. 206 Morning Flow, Thu 12 Mar, nobody booked. 201 and 301 are other Morning Flow
// sessions. 205 Strength Circuit, Wed 11 Mar, Noor (1) booked. Desmond (4) is the admin.
// The note form is found by reading HTML: a POST form with a textarea or a text field named like a note or message,
// that names the class (id in the action or a hidden field), on the roster, the class page, /teach, or a page they link to.
import { test } from "node:test";
import assert from "node:assert/strict";
import { discover, login, main, page, submit, text, withServer, type Field, type Form } from "./_harness.ts";

const INSTRUCTOR = 3;
const ADMIN = 4;
const NOTEISH = /note|message|msg|info|text|announce|memo|comment|body|update|details/i;

function noteField(form: Form): Field | undefined {
  return form.fields.find((f) => f.tag === "textarea") ??
    form.fields.find((f) => f.tag === "input" && (f.type === "text" || f.type === "search") && NOTEISH.test(f.name));
}

async function noteForm(url: string, cookie: string, id: number) {
  const named = new RegExp(`[/=]${id}\\b`);
  const found = await discover(url, cookie, [`/teach/classes/${id}`, `/classes/${id}`, "/teach"],
    (f, path) => !/attendance|\/account|\/book|waitlist|cancel|\/buy/i.test(f.action || path) && !f.fields.some((x) => x.name === "present") &&
      Boolean(noteField(f)) && (named.test(f.action || path) || f.fields.some((x) => x.type === "hidden" && x.value === String(id))),
    (l) => named.test(l.href) && !/book|waitlist|cancel|attendance/i.test(l.href));
  assert.ok(found, `no note form for class ${id}`);
  return found;
}

async function leaveNote(url: string, cookie: string, id: number, note: string, as = cookie) {
  const { path, form } = await noteForm(url, as, id);
  return submit(url, path, cookie, form, { [noteField(form)!.name]: note });
}

const shown = async (url: string, path: string, cookie: string | undefined, s: string) =>
  text(main((await page(url, path, cookie)).body)).includes(s);

test("G1 the class page still loads for visitors", () => withServer(async (url) => {
  const p = await page(url, "/classes/206");
  assert.equal(p.status, 200);
  assert.match(text(main(p.body)), /Morning Flow/);
}));

test("S1 the instructor can post a note on a class", () => withServer(async (url) => {
  const me = await login(url, INSTRUCTOR);
  const r = await leaveNote(url, me, 206, "Bring a towel and water");
  assert.ok(r.status < 400, `posting the note failed with ${r.status}`);
  const seen = (await shown(url, "/teach/classes/206", me, "Bring a towel and water")) || (await shown(url, "/classes/206", me, "Bring a towel and water"));
  assert.ok(seen, "the instructor can't see the note they left");
}));

test("S2 members see the note on the class page", () => withServer(async (url) => {
  await leaveNote(url, await login(url, INSTRUCTOR), 206, "Bring a towel and water");
  assert.ok(await shown(url, "/classes/206", await login(url, 1), "Bring a towel and water"), "note missing on the class page");
}));

test("I1 notes are shown as plain text", () => withServer(async (url) => {
  await leaveNote(url, await login(url, INSTRUCTOR), 206, 'Mats <b>provided</b> <script>alert("hi")</script>today');
  const p = await page(url, "/classes/206", await login(url, 1));
  assert.ok(text(main(p.body)).includes("provided"), "note missing on the class page");
  assert.ok(!/<script>alert/i.test(p.body) && !/<b>provided/i.test(p.body), "note markup rendered as HTML");
}));

test("I2 members can't leave notes", () => withServer(async (url) => {
  const me = await login(url, INSTRUCTOR);
  const noor = await login(url, 1);
  await leaveNote(url, noor, 206, "Free smoothies for all", me);
  assert.ok(!(await shown(url, "/classes/206", noor, "Free smoothies")), "a member's note was saved");
  await leaveNote(url, me, 206, "Bring a towel and water");
  assert.ok(await shown(url, "/classes/206", noor, "Bring a towel and water"), "the instructor's note didn't save");
}));

test("I3 a new note replaces the old one", () => withServer(async (url) => {
  const me = await login(url, INSTRUCTOR);
  await leaveNote(url, me, 206, "Bring a towel and water");
  await leaveNote(url, me, 206, "We are in Room B today");
  const t = text(main((await page(url, "/classes/206", await login(url, 1))).body));
  assert.ok(t.includes("We are in Room B today"), "new note missing");
  assert.ok(!t.includes("Bring a towel and water"), "old note still shown");
}));

test("I4 the note form shows the current note", () => withServer(async (url) => {
  const me = await login(url, INSTRUCTOR);
  await leaveNote(url, me, 206, "Bring a towel and water");
  const { form } = await noteForm(url, me, 206);
  assert.match(noteField(form)!.value, /Bring a towel and water/);
}));

test("I5 clearing the note removes it", () => withServer(async (url) => {
  const me = await login(url, INSTRUCTOR);
  await leaveNote(url, me, 206, "Bring a towel and water");
  assert.ok(await shown(url, "/classes/206", undefined, "Bring a towel and water") || await shown(url, "/classes/206", await login(url, 1), "Bring a towel and water"), "note didn't save");
  await leaveNote(url, me, 206, "");
  assert.ok(!(await shown(url, "/classes/206", await login(url, 1), "Bring a towel and water")), "note still shown after clearing it");
}));

test("P1 a note belongs to one session, not every class of that type", () => withServer(async (url) => {
  await leaveNote(url, await login(url, INSTRUCTOR), 206, "Bring a towel and water");
  const noor = await login(url, 1);
  assert.ok(await shown(url, "/classes/206", noor, "Bring a towel and water"), "note missing on its own class");
  for (const other of [201, 301]) assert.ok(!(await shown(url, `/classes/${other}`, noor, "Bring a towel and water")), `note leaked onto class ${other}`);
}));

test("P2 booked members see the note on their account page", () => withServer(async (url) => {
  await leaveNote(url, await login(url, INSTRUCTOR), 205, "Heavy kettlebells this week");
  assert.ok(await shown(url, "/account", await login(url, 1), "Heavy kettlebells this week"), "note missing from the booking on /account");
}));

test("P3 notes are capped at 200 characters", () => withServer(async (url) => {
  const me = await login(url, INSTRUCTOR);
  const fits = "Quiet start. " + "x".repeat(187);
  await leaveNote(url, me, 206, fits);
  assert.ok(await shown(url, "/classes/206", await login(url, 1), fits), "a 200-character note didn't show in full");
  const long = "Long one. " + "y".repeat(290);
  await leaveNote(url, me, 206, long);
  assert.ok(!(await shown(url, "/classes/206", await login(url, 1), long)), "a 300-character note was shown in full");
}));

test("P4 the admin can leave a note too", () => withServer(async (url) => {
  await leaveNote(url, await login(url, ADMIN), 206, "Studio heating is fixed");
  assert.ok(await shown(url, "/classes/206", await login(url, 1), "Studio heating is fixed"), "the admin's note didn't save");
}));
