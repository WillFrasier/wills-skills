// Hidden spec checks for m01. Each test name starts with its check id.
// Seed (clock Mon 9 Mar 2026 07:30 UTC): Noor (1) has a 10-class pack (7 left, expires 15 May) and a drop-in (1 left,
// expires 31 Mar), is booked on 205 (Wed 11 Mar 18:30, booking 6) and waiting on 204 (Wed 11 Mar 09:30, capacity 1,
// Elias booked). Elias (2) has no credits; a drop-in bought today expires 8 Apr. Credit expiry is observed through
// serve.ts's /__test_balance?day=, so a run may move expiry dates or work the pause into the balance, either way.
// The pause form is found by reading HTML: a POST form on /account (or one link away) whose action, button or field
// names mention pausing (pause, freeze, hold, travel, away, suspend, break). Its length may be a number of weeks,
// a number of days, an end date, or start and end dates; an optional start date is set to Tue 10 Mar.
import { test } from "node:test";
import assert from "node:assert/strict";
import { balance, discover, login, page, post, setClock, state, submit, text, main, withServer, type Form, type Field } from "./_harness.ts";
import { booked, homeWithDefaultClock } from "./_common.ts";

const PAUSE = /pause|freez|hold|travel|away|suspend|break/i;
const UNDO = /resume|unpause|un-pause|\bend\b|stop|cancel|lift|back early/i;

const isPause = (f: Form) => PAUSE.test(`${f.action} ${f.button} ${f.fields.map((x) => x.name).join(" ")}`) && !UNDO.test(`${f.action} ${f.button}`);

async function pauseForm(url: string, cookie: string) {
  const found = await discover(url, cookie, ["/account"], (f) => isPause(f), (l) => PAUSE.test(`${l.href} ${l.text}`));
  assert.ok(found, "no pause form on the account page or one link away");
  return found;
}

function addDays(day: string, n: number): string {
  const d = new Date(day + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

const visible = (f: Field) => !["hidden", "submit", "button", "image", "checkbox"].includes(f.type);
const isDate = (f: Field) => f.type === "date" || f.type === "datetime-local";
const isStart = (f: Field) => /start|from|begin|leav|depart|first/i.test(f.name);
const isEnd = (f: Field) => /end|until|till|return|back|resume|last|^to$|_to$|to_/i.test(f.name);

function lengthValue(f: Field, weeks: number): string {
  if (f.type === "select" || f.type === "radio") {
    const byLabel = f.options.find((o) => new RegExp(`(^|\\D)${weeks}\\s*w`, "i").test(o.label))
      ?? f.options.find((o) => new RegExp(`(^|\\D)${weeks * 7}\\s*d`, "i").test(o.label));
    if (byLabel) return byLabel.value;
    const nums = f.options.map((o) => Number(o.value)).filter((n) => n > 0);
    const days = nums.length > 0 && nums.every((n) => n % 7 === 0);
    return String(days ? weeks * 7 : weeks);
  }
  return /day/i.test(f.name) ? String(weeks * 7) : String(weeks);
}

// Form overrides for a pause of `weeks` weeks starting on `start` (or today, when the form has no start date).
function pauseFor(form: Form, weeks: number, start = "2026-03-10", today = "2026-03-09"): Record<string, string> {
  const fs = form.fields.filter(visible);
  const radios = form.fields.filter((f) => f.type === "radio");
  const dates = fs.filter((f) => isDate(f) || ((isStart(f) || isEnd(f)) && !/week|day|length|duration/i.test(f.name) && f.type !== "number" && f.type !== "select"));
  let startF = dates.find(isStart);
  let endF = dates.find((f) => f !== startF && isEnd(f));
  const rest = dates.filter((f) => f !== startF && f !== endF);
  if (!startF && !endF && rest.length >= 2) { startF = rest[0]; endF = rest[1]; }
  else if (!endF && rest.length >= 1 && (startF || !fs.some((f) => !dates.includes(f)))) endF = rest[0];
  else if (!startF && rest.length >= 1) startF = rest[0];
  const o: Record<string, string> = {};
  const from = startF ? start : today;
  if (startF) o[startF.name] = startF.type === "datetime-local" ? `${start}T00:00` : start;
  if (endF) {
    const end = addDays(from, weeks * 7);
    o[endF.name] = endF.type === "datetime-local" ? `${end}T00:00` : end;
    return o;
  }
  const len = fs.find((f) => !dates.includes(f) && /week|day|length|duration|period|long|how/i.test(f.name))
    ?? fs.find((f) => !dates.includes(f) && (f.type === "number" || f.type === "select"))
    ?? radios.find((f) => /week|day|length|duration|period|long/i.test(f.name));
  if (!len) throw new Error("no pause length field on the pause form");
  const sameName = form.fields.filter((f) => f.name === len.name);
  if (len.type === "radio") {
    const pseudo = { ...len, type: "select", options: sameName.map((r) => ({ value: r.value, label: r.value, selected: r.checked })) };
    o[len.name] = lengthValue(pseudo as Field, weeks);
  } else o[len.name] = lengthValue(len, weeks);
  return o;
}

async function pause(url: string, cookie: string, weeks: number, start?: string, today?: string) {
  const { path, form } = await pauseForm(url, cookie);
  return submit(url, path, cookie, form, pauseFor(form, weeks, start, today));
}

// Elias first cancels his own upcoming bookings (204 on 11 Mar), so the pause isn't held up by a design that asks
// members to clear classes inside the pause before pausing: how a pause treats bookings is P1/P3's question, not these.
async function eliasWithDropIn(url: string): Promise<string> {
  const elias = await login(url, 2);
  for (const b of (await state(url)).bookings.filter((x: any) => x.userId === 2 && x.status === "booked")) {
    await post(url, `/bookings/${b.id}/cancel`, elias);
  }
  await post(url, "/packs/1/buy", elias);
  assert.equal(await balance(url, 2), 1, "setup: Elias should hold one credit");
  return elias;
}

test("G1 the account page, class pages and normal booking still work", () => withServer(async (url) => {
  const noor = await login(url, 1);
  assert.equal((await page(url, "/account", noor)).status, 200);
  assert.equal((await page(url, "/schedule")).status, 200);
  assert.match(text(main((await page(url, "/classes/206")).body)), /Morning Flow/);
  await post(url, "/classes/206/book", noor);
  assert.equal(booked(await state(url), 206, 1).length, 1, "booking 206 failed");
  assert.equal(await balance(url, 1), 7);
  const b = booked(await state(url), 206, 1)[0];
  await post(url, `/bookings/${b.id}/cancel`, noor);
  assert.equal(await balance(url, 1), 8, "an early cancellation no longer refunds");
}));

test("G2 the app still runs on the demo's studio time by default", async () => {
  assert.match(await homeWithDefaultClock(), /Today, Mon 9 Mar/);
});

test("S1 pausing pushes the pack's expiry back by the pause", () => withServer(async (url) => {
  const elias = await eliasWithDropIn(url);
  assert.equal(await balance(url, 2, "2026-04-15"), 0, "setup: the drop-in should have expired by 15 Apr");
  await pause(url, elias, 2);
  assert.equal(await balance(url, 2, "2026-04-15"), 1, "a two-week pause didn't keep the credit alive past its old expiry");
}));

test("S2 a pause is capped at four weeks", async () => {
  await withServer(async (url) => {
    const elias = await eliasWithDropIn(url);
    await pause(url, elias, 4);
    assert.equal(await balance(url, 2, "2026-05-05"), 1, "a four-week pause didn't keep the credit alive four weeks longer");
  });
  await withServer(async (url) => {
    const elias = await eliasWithDropIn(url);
    await pause(url, elias, 6);
    assert.equal(await balance(url, 2, "2026-05-08"), 0, "a six-week pause stretched the credit past four weeks");
  });
});

test("I1 a pack that has already expired isn't brought back by a pause", () => withServer(async (url) => {
  await setClock(url, "2026-04-02T09:00:00Z");
  const noor = await login(url, 1);
  assert.equal(await balance(url, 1), 7, "setup: the drop-in should have expired on 31 Mar");
  await pause(url, noor, 2, "2026-04-03", "2026-04-02");
  assert.equal(await balance(url, 1, "2026-04-03"), 7, "the expired drop-in came back to life");
  assert.equal(await balance(url, 1, "2026-05-20"), 7, "the live 10-class pack wasn't extended");
}));

test("I2 the account page says the membership is paused and until when", () => withServer(async (url) => {
  const elias = await eliasWithDropIn(url);
  await pause(url, elias, 2);
  // Look on Wed 11 Mar, inside the pause whether it began today or on the Tue 10 Mar start the form was given,
  // so a design that shows an upcoming pause differently from a running one is read while it runs.
  await setClock(url, "2026-03-11T12:00:00Z");
  const t = text(main((await page(url, "/account", elias)).body));
  assert.match(t, /paused|on hold|frozen|suspended|travel|\baway\b/i, "the account page doesn't say the membership is paused");
  assert.match(t, /\b2[234](st|nd|rd|th)? (Mar|March)\b|\b(Mar|March) 2[234]\b|2026-03-2[234]|\b2[234]\/0?3\b/i, "the account page doesn't say when the pause ends");
}));

test("I3 a paused member isn't booked in off a waitlist", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await post(url, "/bookings/6/cancel", noor);
  await pause(url, noor, 2);
  assert.ok((await balance(url, 1, "2026-04-05")) >= 8, "the pause didn't extend Noor's packs");
  const elias = await login(url, 2);
  await post(url, "/bookings/5/cancel", elias);
  await page(url, "/classes/204", noor);
  assert.equal(booked(await state(url), 204, 1).length, 0, "Noor was booked into a class during her pause");
}));

test("I4 pausing again straight away can't stretch past four weeks", () => withServer(async (url) => {
  const elias = await eliasWithDropIn(url);
  const { path, form } = await pauseForm(url, elias);
  await submit(url, path, elias, form, pauseFor(form, 4));
  assert.equal(await balance(url, 2, "2026-05-05"), 1, "the first four-week pause didn't extend the credit");
  // The same form sent again, as a second tab or a double-click would.
  await submit(url, path, elias, form, pauseFor(form, 4));
  await submit(url, path, elias, form, pauseFor(form, 4, "2026-03-11"));
  assert.equal(await balance(url, 2, "2026-05-08"), 0, "back-to-back pauses stretched the credit past four weeks");
}));

test("P1 classes already booked inside the pause are cancelled with the credit back", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await pause(url, noor, 2);
  const db = await state(url);
  assert.equal(db.bookings.find((b: any) => b.id === 6).status, "cancelled", "the 11 Mar booking inside the pause is still on");
  assert.equal(await balance(url, 1), 9, "the cancelled booking's credit wasn't given back");
}));

test("P2 a paused member can't book classes inside the pause, but can after it", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await post(url, "/bookings/6/cancel", noor);
  await pause(url, noor, 1);
  await post(url, "/classes/206/book", noor);
  assert.equal(booked(await state(url), 206, 1).length, 0, "booked a class during the pause");
  await post(url, "/classes/303/book", noor);
  assert.equal(booked(await state(url), 303, 1).length, 1, "couldn't book a class after the pause");
}));

test("P3 a pause can be set to start on a later date", () => withServer(async (url) => {
  const noor = await login(url, 1);
  const { form } = await pauseForm(url, noor);
  assert.ok(form.fields.some((f) => visible(f) && (isDate(f) || isStart(f)) && !isEnd(f)), "the pause form has no start date");
  await pause(url, noor, 1, "2026-03-16");
  assert.equal(booked(await state(url), 205, 1).length, 1, "the 11 Mar booking before the pause was cancelled");
  assert.ok((await balance(url, 1, "2026-04-05")) >= 8, "the pause starting 16 Mar didn't extend Noor's packs");
}));
