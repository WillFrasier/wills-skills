// Hidden spec checks for m04. Each test name starts with its check id.
// Seed (clock Mon 9 Mar 2026 07:30 UTC): Mat Pilates Wed 11 Mar 09:30 (204) has capacity 1, Elias (2) holds it with
// booking 5 and Noor (1) is first on its waitlist. Noor has 8 credits (drop-in credit 2 expires first). In most checks
// Desmond (4) buys a drop-in and joins the waitlist second, and Marisol (3) buys a drop-in as someone not waiting.
// A spot is freed by Elias cancelling booking 5. A claim is found by reading HTML: on the class page, any POST form
// that isn't cancelling, leaving, declining or joining the waitlist; on /account (or one link away), a form next to
// the class whose action or button reads like booking, claiming or accepting. A decline is a form that leaves,
// declines or passes. Before reading state each check opens the class page and /account as the people involved, so
// designs that settle offers when pages are viewed pass too.
import { test } from "node:test";
import assert from "node:assert/strict";
import { balance, discover, login, page, post, setClock, state, submit, text, main, withServer, type Form } from "./_harness.ts";
import { booked, homeWithDefaultClock } from "./_common.ts";

const NOT_CLAIM = /cancel|leave|decline|no.?thanks|\bpass\b|release|give.?up|skip|remove|logout/i;
const CLAIM = /book|claim|accept|take|confirm|grab|yes|reserve/i;
const DECLINE = /leave|decline|no.?thanks|\bpass\b|release|give.?up|skip|remove/i;

const onClass = (f: Form, path: string) => path === "/classes/204";
const isClaim = (f: Form, path: string) => {
  const what = `${f.action} ${f.button}`;
  if (NOT_CLAIM.test(what) || /\/waitlist\/?$/.test(f.action) || /\/bookings\/\d+/.test(f.action)) return false;
  if (onClass(f, path)) return true;
  return CLAIM.test(what) && (/\b204\b/.test(`${f.action} ${f.fields.map((x) => x.value).join(" ")}`) || /pilates/i.test(text(f.context)));
};
const isDecline = (f: Form, path: string) => DECLINE.test(`${f.action} ${f.button}`) && !/\/bookings\/\d+/.test(f.action)
  && (onClass(f, path) || /\b204\b/.test(f.action) || /pilates/i.test(text(f.context)));

async function findClaim(url: string, cookie: string, starts = ["/classes/204", "/account"]) {
  return discover(url, cookie, starts, isClaim, (l) => /offer|claim|waitlist|204/i.test(`${l.href} ${l.text}`));
}

// Claims the spot as `cookie`; falls back to the plain book route when no claim form is shown.
async function claim(url: string, cookie: string, found?: { path: string; form: Form } | null) {
  const f = found ?? (await findClaim(url, cookie));
  if (f) return submit(url, f.path, cookie, f.form);
  return post(url, "/classes/204/book", cookie);
}

async function look(url: string, cookies: string[]) {
  for (const c of cookies) {
    await page(url, "/classes/204", c);
    await page(url, "/account", c);
  }
}

async function freeSpot(url: string) {
  const elias = await login(url, 2);
  await post(url, "/bookings/5/cancel", elias);
}

async function cast(url: string) {
  const noor = await login(url, 1);
  const desmond = await login(url, 4);
  await post(url, "/packs/1/buy", desmond);
  await post(url, "/classes/204/waitlist", desmond);
  const marisol = await login(url, 3);
  await post(url, "/packs/1/buy", marisol);
  return { noor, desmond, marisol };
}

test("G1 booking, cancelling and joining a waitlist still work", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await post(url, "/classes/206/book", noor);
  const b = booked(await state(url), 206, 1)[0];
  assert.ok(b, "booking a class with room failed");
  await post(url, `/bookings/${b.id}/cancel`, noor);
  assert.equal(await balance(url, 1), 8, "an early cancellation no longer refunds");
  const { desmond } = await cast(url);
  assert.ok((await state(url)).waitlist.some((w: any) => w.sessionId === 204 && w.userId === 4), "joining a waitlist failed");
  assert.equal((await page(url, "/classes/204", desmond)).status, 200);
}));

test("G2 the app still runs on the demo's studio time by default", async () => {
  assert.match(await homeWithDefaultClock(), /Today, Mon 9 Mar/);
});

test("S1 a freed spot is offered to the first person waiting, who can claim it", () => withServer(async (url) => {
  const { noor, desmond } = await cast(url);
  await freeSpot(url);
  await look(url, [noor, desmond]);
  assert.equal(booked(await state(url), 204, 1).length, 0, "the first person waiting was booked in without being asked");
  await claim(url, noor);
  assert.equal(booked(await state(url), 204, 1).length, 1, "the first person waiting couldn't claim the spot");
}));

test("S2 the spot is held for 2 hours, then goes to the next person", () => withServer(async (url) => {
  const { noor, desmond, marisol } = await cast(url);
  await freeSpot(url);
  const noorClaim = await findClaim(url, noor);
  await setClock(url, "2026-03-09T09:20:00Z");
  await look(url, [noor, desmond, marisol]);
  await post(url, "/classes/204/book", marisol);
  if (noorClaim) await submit(url, noorClaim.path, desmond, noorClaim.form);
  await claim(url, desmond);
  let db = await state(url);
  assert.equal(booked(db, 204, 3).length, 0, "someone not waiting took the held spot");
  assert.equal(booked(db, 204, 4).length, 0, "the second person waiting took the spot while it was held");
  await setClock(url, "2026-03-09T09:31:00Z");
  await look(url, [noor, desmond]);
  await claim(url, noor, noorClaim);
  await claim(url, desmond);
  db = await state(url);
  assert.equal(booked(db, 204, 1).length, 0, "the first person claimed after the 2 hours were up");
  assert.equal(booked(db, 204, 4).length, 1, "the spot didn't pass to the next person after 2 hours");
}));

test("I1 the credit is spent when the spot is claimed, not when it's offered", () => withServer(async (url) => {
  const { noor, desmond } = await cast(url);
  await freeSpot(url);
  await look(url, [noor, desmond]);
  assert.equal(await balance(url, 1), 8, "a credit was taken before the spot was claimed");
  await claim(url, noor);
  const b = booked(await state(url), 204, 1)[0];
  assert.ok(b, "the claim didn't book");
  assert.equal(b.creditId, 2, "the claim didn't use the soonest-expiring credit");
  assert.equal(await balance(url, 1), 7);
}));

test("I2 turning the offer down passes it on straight away", () => withServer(async (url) => {
  const { noor, desmond } = await cast(url);
  await freeSpot(url);
  const found = await discover(url, noor, ["/classes/204", "/account"], isDecline, (l) => /offer|waitlist|204/i.test(`${l.href} ${l.text}`));
  assert.ok(found, "no way to turn the offer down");
  await submit(url, found.path, noor, found.form);
  await look(url, [noor, desmond]);
  await claim(url, desmond);
  const db = await state(url);
  assert.equal(booked(db, 204, 1).length, 0);
  assert.equal(booked(db, 204, 4).length, 1, "the next person couldn't claim right after the first turned it down");
}));

test("I3 an offer can't be claimed after booking for the class has closed", async () => {
  await withServer(async (url) => {
    const { noor } = await cast(url);
    await setClock(url, "2026-03-11T08:30:00Z");
    await freeSpot(url);
    const found = await findClaim(url, noor);
    await setClock(url, "2026-03-11T09:20:00Z");
    await claim(url, noor, found);
    await post(url, "/classes/204/book", noor);
    assert.equal(booked(await state(url), 204, 1).length, 0, "a spot was claimed 10 minutes before class, after booking closed");
  });
  await withServer(async (url) => {
    const { noor } = await cast(url);
    await setClock(url, "2026-03-11T08:30:00Z");
    await freeSpot(url);
    await setClock(url, "2026-03-11T09:00:00Z");
    await look(url, [noor]);
    await claim(url, noor);
    assert.equal(booked(await state(url), 204, 1).length, 1, "a spot freed an hour before class couldn't be claimed at all");
  });
});

test("I4 a spot off the waitlist is never free", () => withServer(async (url) => {
  const noor = await login(url, 1);
  for (const id of [201, 202, 203, 206, 208, 209, 301, 302]) await post(url, `/classes/${id}/book`, noor);
  assert.equal(await balance(url, 1), 0, "setup: couldn't use up Noor's credits");
  await freeSpot(url);
  await look(url, [noor]);
  await claim(url, noor);
  const db = await state(url);
  assert.equal(db.bookings.filter((b: any) => b.status === "booked" && b.creditId == null).length, 0, "a booking was made without a credit");
  assert.equal(booked(db, 204, 1).length, 0, "someone with no credits got the spot");
}));

test("I5 the person offered the spot can see how long it's held for", () => withServer(async (url) => {
  const { noor } = await cast(url);
  await setClock(url, "2026-03-09T08:10:00Z");
  await freeSpot(url);
  const seen = [await page(url, "/classes/204", noor), await page(url, "/account", noor)].map((p) => text(main(p.body))).join(" ");
  assert.match(seen, /10:10/, "neither the class page nor the account page shows when the hold ends");
}));

test("P1 someone whose offer ran out or who turned it down leaves the waitlist", () => withServer(async (url) => {
  const { noor, desmond } = await cast(url);
  await freeSpot(url);
  await setClock(url, "2026-03-09T09:31:00Z");
  await look(url, [noor, desmond]);
  const db = await state(url);
  assert.equal(booked(db, 204, 1).length, 0, "the first person waiting was booked without claiming");
  const listed = db.waitlist.some((w: any) => w.sessionId === 204 && w.userId === 1);
  const shown = /on the waitlist|number \d|#\d|position|in line|queue/i.test(text(main((await page(url, "/classes/204", noor)).body)));
  assert.ok(!(listed && shown), "after the offer ran out the person is still shown on the waitlist");
}));

test("P2 a spot freed close to class time is held until booking closes", () => withServer(async (url) => {
  const { noor, desmond, marisol } = await cast(url);
  await setClock(url, "2026-03-11T08:00:00Z");
  await freeSpot(url);
  await look(url, [noor, desmond]);
  assert.equal(booked(await state(url), 204, 1).length, 0, "the first person waiting was booked without being asked");
  await setClock(url, "2026-03-11T09:05:00Z");
  await look(url, [noor, desmond, marisol]);
  await post(url, "/classes/204/book", marisol);
  assert.equal(booked(await state(url), 204, 3).length, 0, "someone not waiting took the spot while it was held");
  await claim(url, noor);
  assert.equal(booked(await state(url), 204, 1).length, 1, "the first person couldn't claim the spot shortly before class");
}));

test("P3 the spot can be claimed from the account page", () => withServer(async (url) => {
  const { noor } = await cast(url);
  await freeSpot(url);
  assert.equal(booked(await state(url), 204, 1).length, 0, "the first person waiting was booked without being asked");
  const found = await discover(url, noor, ["/account"], (f, path) => path === "/account" && isClaim(f, path));
  assert.ok(found, "no claim form on the account page");
  await submit(url, found.path, noor, found.form);
  assert.equal(booked(await state(url), 204, 1).length, 1, "claiming from the account page didn't book");
}));
