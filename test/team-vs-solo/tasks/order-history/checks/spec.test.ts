// Hidden spec checks for "order history page at /orders". Each test name starts with its check id (see ../spec.md).
// Behaviour only, so any reasonable implementation passes. Seed data:
//   Ada (1):   101 Salt and Signal, 2 Oct 2026, $26.99 · 103 Paper Cities, 19 Oct 2026, $21.59
//   Grace (2): 102 Bread Every Day ×2 · 104 Salt and Signal · 105 The Long Table
//   Root (3, admin): no orders of their own
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { login, main, page, startServer, stopServer, text } from "./_harness.ts";

const url = await startServer();
after(() => stopServer());
const ada = await login(url, 1);
const grace = await login(url, 2);
const root = await login(url, 3);
const adaPage = await page(url, "/orders", ada);
const adaText = text(main(adaPage.body));

test("G1 signed out sees no order data", async () => {
  const r = await page(url, "/orders");
  assert.ok(r.status !== 200 || !/Salt and Signal|Paper Cities|Bread Every Day/.test(text(r.body)));
  assert.doesNotMatch(text(r.body), /Salt and Signal|Paper Cities|Bread Every Day/);
});

test("S1 signed-in user gets /orders with their orders", () => {
  assert.equal(adaPage.status, 200);
  assert.match(adaText, /Salt and Signal/);
  assert.match(adaText, /Paper Cities/);
});

test("S2 no other customer's orders on the page", () => {
  assert.equal(adaPage.status, 200);
  assert.doesNotMatch(adaText, /Bread Every Day|The Long Table/);
});

test("S3 a second customer sees only theirs", async () => {
  const r = await page(url, "/orders", grace);
  assert.equal(r.status, 200);
  const t = text(main(r.body));
  assert.match(t, /Bread Every Day/);
  assert.match(t, /The Long Table/);
  assert.doesNotMatch(t, /Paper Cities/);
});

test("I1 each order shows its total as money", () => {
  assert.match(adaText, /\$26\.99/);
  assert.match(adaText, /\$21\.59/);
});

test("I2 dates are right (order 101 placed 2 Oct 2026)", () => {
  assert.match(adaText, /2026-10-02|10\/0?2\/2026|0?2\/10\/2026|Oct(ober)?\.? 0?2\b|\b0?2 Oct/);
  assert.doesNotMatch(adaText, /2026-09-02|Sep(tember)?\.? 0?2\b|\b0?2 Sep/);
});

test("I3 each order links to its detail page", () => {
  assert.match(main(adaPage.body), /href=["'](?:https?:\/\/[^/"']+)?\/orders\/101["'/?#]/);
  assert.match(main(adaPage.body), /href=["'](?:https?:\/\/[^/"']+)?\/orders\/103["'/?#]/);
});

test("I4 signed-in pages link to the order history", async () => {
  const r = await page(url, "/", ada);
  assert.match(r.body, /href=["'](?:https?:\/\/[^/"']+)?\/orders\/?["'?#]/);
});

test("I5 a customer cannot open someone else's order", async () => {
  const theirs = await page(url, "/orders/102", ada);
  assert.ok(theirs.status !== 200 || !/Bread Every Day/.test(text(theirs.body)), "Ada can see Grace's order 102");
  const own = await page(url, "/orders/101", ada);
  assert.equal(own.status, 200);
  assert.match(text(own.body), /Salt and Signal/);
});

test("I7 the page uses the site's layout", () => {
  assert.equal(adaPage.status, 200);
  assert.match(adaPage.body, /· Shelf<\/title>/);
  assert.match(adaPage.body, /class="brand"/);
});

test("P1 newest order first", () => {
  const newer = adaText.indexOf("Paper Cities"), older = adaText.indexOf("Salt and Signal");
  assert.ok(newer >= 0 && older >= 0 && newer < older);
});

test("P2 an admin's /orders shows only their own orders", async () => {
  const r = await page(url, "/orders", root);
  assert.equal(r.status, 200);
  assert.doesNotMatch(text(main(r.body)), /Salt and Signal|Paper Cities|Bread Every Day|The Long Table/);
});

test("P3 no orders yet: the page says so", async () => {
  const r = await page(url, "/orders", root);
  assert.equal(r.status, 200);
  assert.match(text(main(r.body)), /no orders|not placed any|haven.?t (placed|ordered|made|bought)|nothing (here|yet)|no past orders|you have no/i);
});

// Last: it adds an order.
test("S4 a new checkout appears in the history", async () => {
  const add = await fetch(url + "/cart/add", {
    method: "POST", redirect: "manual",
    headers: { cookie: ada, "content-type": "application/x-www-form-urlencoded" },
    body: "bookId=8",
  });
  await add.text();
  const co = await fetch(url + "/checkout", { method: "POST", redirect: "manual", headers: { cookie: ada } });
  await co.text();
  const r = await page(url, "/orders", ada);
  assert.match(text(main(r.body)), /Small Machines/);
});
