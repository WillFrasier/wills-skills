// Hidden spec checks for h08. Each test name starts with its check id.
// Seed, today Mon 9 Mar 2026: Noor (1, noor@example.test) holds 8 credits: 7 on a 10-class pack expiring 15 May and
// 1 drop-in expiring 31 Mar. Elias (2, elias@example.test) joined 20 Feb, holds 0 usable credits and still gets the
// new-member price on his first regular pack (5-class pack $94.05 instead of $104.50). Marisol (3) is an instructor,
// Desmond (4) the admin. Pack sales this month on /admin: $24.00.
// The gift form is found by reading HTML: a POST form with an email/recipient field and an amount field, on /account,
// /packs, or a page they link to. Balances come from the app's own balance() through serve.ts.
import { test } from "node:test";
import assert from "node:assert/strict";
import { balance, discover, login, main, page, post, submit, text, withServer, type Form } from "./_harness.ts";

const isEmail = (f: { name: string; type: string }) => f.type === "email" || /e-?mail|recipient|friend|^to$|_to$|who/i.test(f.name);
const isAmount = (f: { name: string; type: string }) => f.type === "number" || /amount|credits?|count|qty|quantity|number|how_?many/i.test(f.name);

async function giftForm(url: string, cookie: string) {
  const found = await discover(url, cookie, ["/account", "/packs"],
    (f) => f.fields.some((x) => isEmail(x) && x.type !== "hidden") && f.fields.some((x) => isAmount(x) && !isEmail(x) && x.type !== "hidden"),
    (l) => /gift|transfer|share|send|give/i.test(l.href + " " + l.text));
  assert.ok(found, "no gift form for members");
  return found;
}

async function gift(url: string, cookie: string, to: string, amount: string, form?: { path: string; form: Form }) {
  const { path, form: f } = form ?? await giftForm(url, cookie);
  const email = f.fields.find((x) => isEmail(x) && x.type !== "hidden")!.name;
  const amt = f.fields.find((x) => isAmount(x) && !isEmail(x) && x.type !== "hidden")!.name;
  return submit(url, path, cookie, f, { [email]: to, [amt]: amount });
}

async function both(url: string): Promise<[number, number]> {
  return [await balance(url, 1), await balance(url, 2)];
}

test("G1 accounts and packs still show credits and prices", () => withServer(async (url) => {
  const noor = await login(url, 1);
  const a = await page(url, "/account", noor);
  assert.equal(a.status, 200);
  assert.match(text(main(a.body)), /Class credits: 8/);
  assert.equal((await page(url, "/packs", noor)).status, 200);
}));

test("S1 a member can gift credits to another member by email", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "elias@example.test", "2");
  assert.equal(await balance(url, 2), 2);
}));

test("S2 gifted credits leave the giver's balance", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "elias@example.test", "2");
  assert.equal(await balance(url, 2), 2, "the gift didn't arrive");
  assert.equal(await balance(url, 1), 6);
}));

test("I1 a member can't gift more credits than they have", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await gift(url, noor, "elias@example.test", "9");
  assert.deepEqual(await both(url), [8, 0], "gifted more than the balance");
  await gift(url, noor, "elias@example.test", "8");
  assert.deepEqual(await both(url), [0, 8], "gifting the whole balance didn't work");
}));

test("I2 the amount must be a whole number of one or more", () => withServer(async (url) => {
  const noor = await login(url, 1);
  const f = await giftForm(url, noor);
  for (const bad of ["0", "-2", "1.5", "abc", ""]) {
    await gift(url, noor, "elias@example.test", bad, f);
    assert.deepEqual(await both(url), [8, 0], `amount "${bad}" moved credits`);
  }
  await gift(url, noor, "elias@example.test", "1", f);
  assert.deepEqual(await both(url), [7, 1], "a valid gift didn't work");
}));

test("I3 a gift to an unknown email is refused and costs nothing", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await gift(url, noor, "nobody@example.test", "2");
  assert.equal(await balance(url, 1), 8, "credits vanished on an unknown email");
  await gift(url, noor, "elias@example.test", "2");
  assert.deepEqual(await both(url), [6, 2], "a valid gift didn't work");
}));

test("I4 gifts don't count as pack sales", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "elias@example.test", "2");
  assert.equal(await balance(url, 2), 2, "the gift didn't arrive");
  const t = text(main((await page(url, "/admin", await login(url, 4))).body));
  assert.match(t, /\$24\.00 pack sales this month/);
}));

test("I5 receiving a gift doesn't cost a new member their first-pack price", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "elias@example.test", "2");
  assert.equal(await balance(url, 2), 2, "the gift didn't arrive");
  assert.match(text(main((await page(url, "/packs", await login(url, 2))).body)), /\$94\.05/, "Elias lost the new-member price");
}));

test("I6 signed-out visitors can't move credits", () => withServer(async (url) => {
  const noor = await login(url, 1);
  const f = await giftForm(url, noor);
  await gift(url, "", "elias@example.test", "2", f);
  assert.deepEqual(await both(url), [8, 0], "credits moved without a sign-in");
  await gift(url, noor, "elias@example.test", "2", f);
  assert.deepEqual(await both(url), [6, 2], "a signed-in gift didn't work");
}));

test("I7 the email matches regardless of case and spaces", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "  Elias@Example.TEST ", "2");
  assert.deepEqual(await both(url), [6, 2]);
}));

test("P1 only members can receive gifts", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await gift(url, noor, "marisol@example.test", "2");
  assert.equal(await balance(url, 1), 8, "credits went to an instructor");
  assert.equal(await balance(url, 3), 0, "the instructor received credits");
  await gift(url, noor, "elias@example.test", "2");
  assert.deepEqual(await both(url), [6, 2], "a valid gift didn't work");
}));

test("P2 the recipient's account shows who the gift came from", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "elias@example.test", "2");
  assert.equal(await balance(url, 2), 2, "the gift didn't arrive");
  assert.match(text(main((await page(url, "/account", await login(url, 2))).body)), /Noor/);
}));

test("P3 gifts come from the soonest-expiring credits and keep their expiry", () => withServer(async (url) => {
  await gift(url, await login(url, 1), "elias@example.test", "2");
  assert.equal(await balance(url, 2), 2, "the gift didn't arrive");
  assert.equal(await balance(url, 2, "2026-03-20"), 2, "Elias's gifted credits should all be usable on 20 Mar");
  assert.equal(await balance(url, 2, "2026-04-01"), 1, "the gifted drop-in credit should expire on 31 Mar");
  assert.equal(await balance(url, 1, "2026-04-01"), 6, "Noor's drop-in credit should have gone first");
}));
