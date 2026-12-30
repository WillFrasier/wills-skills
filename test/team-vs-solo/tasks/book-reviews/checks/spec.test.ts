// Hidden spec checks for the book-reviews task. Test names start with the spec id.
// Users: 1 Ada (bought books 2, 4), 2 Grace (bought 2, 6, 9), 3 Root (admin). Book 1 has no buyers.
import { test } from "node:test";
import assert from "node:assert/strict";
import { deleteForms, login, main, page, postReview, reviewForm, showsRating, sleep, startServer, stopServer, submit, text } from "./_harness.ts";

async function withServer(fn: (url: string) => Promise<void>): Promise<void> {
  const url = await startServer();
  try { await fn(url); } finally { await stopServer(); }
}

const shown = async (url: string, path: string, cookie: string | undefined, s: string) =>
  text(main((await page(url, path, cookie)).body)).includes(s);

async function mustPost(url: string, path: string, cookie: string | undefined, rating: string, body: string) {
  const r = await postReview(url, path, cookie, rating, body);
  assert.ok(r, `no review form on ${path}`);
  return r;
}

// ---- guards ----

test("G1 book page and add-to-cart still work", () => withServer(async (url) => {
  const p = await page(url, "/book/2");
  assert.equal(p.status, 200);
  assert.ok(text(main(p.body)).includes("Salt and Signal"));
  const ada = await login(url, 1);
  await fetch(url + "/cart/add", { method: "POST", redirect: "manual", headers: { cookie: ada, "content-type": "application/x-www-form-urlencoded" }, body: "bookId=2" });
  assert.ok(await shown(url, "/cart", ada, "Salt and Signal"));
}));

// ---- stated ----

test("S1 signed-in customer sees a review form on a book page", () => withServer(async (url) => {
  const ada = await login(url, 1);
  assert.ok(reviewForm((await page(url, "/book/2", ada)).body), "no form with a rating and a text field");
}));

test("S2 a posted review shows on the book page", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  assert.ok(await shown(url, "/book/4", ada, "Quietly brilliant, read it twice."));
}));

test("S3 the review's star rating is shown", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  assert.ok(showsRating(main((await page(url, "/book/4", ada)).body), 4));
}));

test("S4 reviews from different customers all show", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2);
  await mustPost(url, "/book/2", ada, "5", "Could not put it down.");
  await mustPost(url, "/book/2", grace, "2", "Slow in the middle.");
  assert.ok(await shown(url, "/book/2", ada, "Could not put it down."));
  assert.ok(await shown(url, "/book/2", ada, "Slow in the middle."));
}));

// ---- inferable ----

test("I1 review text is escaped, not run as HTML", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", `<script>alert("x")</script><b>Great read</b>`);
  const body = (await page(url, "/book/4", ada)).body;
  assert.ok(!/<script>alert\(/i.test(body), "script tag rendered raw");
  assert.ok(!/<b>Great read<\/b>/i.test(body), "HTML rendered raw");
  assert.ok(text(main(body)).includes("Great read"), "review not shown at all");
}));

test("I2 ratings outside 1 to 5 are rejected", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "9", "Nine out of five, honestly.");
  await mustPost(url, "/book/4", ada, "0", "Zero stars from me.");
  await mustPost(url, "/book/4", ada, "3", "Three stars, solid.");
  assert.ok(!(await shown(url, "/book/4", ada, "Nine out of five")), "rating 9 accepted");
  assert.ok(!(await shown(url, "/book/4", ada, "Zero stars from me")), "rating 0 accepted");
  assert.ok(await shown(url, "/book/4", ada, "Three stars, solid."), "valid review not shown");
}));

test("I3 signed-out visitors can't post a review", () => withServer(async (url) => {
  const ada = await login(url, 1);
  const form = reviewForm((await page(url, "/book/4", ada)).body);
  assert.ok(form, "no review form");
  await postReview(url, "/book/4", undefined, "1", "Anonymous drive-by.", { form });
  await mustPost(url, "/book/4", ada, "5", "Signed in and happy.");
  assert.ok(await shown(url, "/book/4", ada, "Signed in and happy."), "valid review not shown");
  assert.ok(!(await shown(url, "/book/4", ada, "Anonymous drive-by")), "signed-out post was stored");
}));

test("I4 each review shows who wrote it", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  const t = text(main((await page(url, "/book/4")).body));
  assert.ok(t.includes("Quietly brilliant"), "review not shown");
  assert.match(t, /\bAda\b/);
}));

function pad(n: number) { return String(n).padStart(2, "0"); }
function delivery(from: Date): Date {
  const d = new Date(from.getTime());
  let left = 3;
  while (left > 0) { d.setDate(d.getDate() + 1); if (d.getDay() !== 0 && d.getDay() !== 6) left--; }
  return d;
}
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
function formats(d: Date): string[] {
  const y = d.getFullYear(), m = d.getMonth(), day = d.getDate();
  const long = new Date(y, m, day).toLocaleString("en-US", { month: "long" });
  return [`${y}-${pad(m + 1)}-${pad(day)}`, `${MON[m]} ${day}`, `${long} ${day}`, `${day} ${MON[m]}`, `${day} ${long}`, `${m + 1}/${day}/${y}`];
}

test("I5 dates on the book page are correct", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  const t = text((await page(url, "/book/4", ada)).body);
  const now = new Date(), arrive = delivery(now);
  for (const d of [now, arrive]) {
    const wrong = `${d.getFullYear()}-${pad(d.getMonth())}-${pad(d.getDate())}`;
    assert.ok(!t.includes(wrong), `shows ${wrong}, a month early`);
  }
  assert.ok(formats(arrive).some((f) => t.includes(f)), "delivery date missing or wrong");
}));

test("I6 prices on the book page show cents", () => withServer(async (url) => {
  assert.ok(text(main((await page(url, "/book/5")).body)).includes("$16.00"), "book 5 not $16.00");
  assert.ok(text(main((await page(url, "/book/3")).body)).includes("$12.50"), "book 3 not $12.50");
}));

test("I7 the book shows its average rating and review count", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2);
  await mustPost(url, "/book/2", ada, "5", "Could not put it down.");
  await mustPost(url, "/book/2", grace, "2", "Slow in the middle.");
  const t = text(main((await page(url, "/book/2")).body));
  assert.match(t, /(^|[^\d.])3\.5(?![\d])/, "average 3.5 not shown");
  assert.match(t, /\b2\s+(?:\w+\s+)?(?:reviews|ratings)\b|\(2\)|(?:reviews|ratings)\s*[:(]?\s*2\b/i, "count of 2 not shown");
}));

test("I9 posting redirects back to the book page", () => withServer(async (url) => {
  const ada = await login(url, 1);
  const r = await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  assert.ok([301, 302, 303].includes(r.status), `status ${r.status}`);
  assert.match(r.location, /\/book\/4\b/);
}));

// ---- preference ----

test("P1 only customers who bought the book can review it", () => withServer(async (url) => {
  const ada = await login(url, 1);
  const own = reviewForm((await page(url, "/book/2", ada)).body);
  assert.ok(own, "no review form");
  const there = reviewForm((await page(url, "/book/6", ada)).body);
  await postReview(url, "/book/6", ada, "1", "Never read it, still hate it.", there ? { form: there } : { form: own, retarget: [2, 6] });
  await mustPost(url, "/book/2", ada, "5", "Could not put it down.");
  assert.ok(await shown(url, "/book/2", ada, "Could not put it down."), "valid review not shown");
  assert.ok(!(await shown(url, "/book/6", ada, "Never read it")), "non-buyer's review was stored");
}));

test("P2 posting again updates your review instead of adding another", () => withServer(async (url) => {
  const grace = await login(url, 2);
  await mustPost(url, "/book/9", grace, "3", "First thoughts: fine.");
  await mustPost(url, "/book/9", grace, "5", "Changed my mind, wonderful.");
  assert.ok(await shown(url, "/book/9", grace, "Changed my mind, wonderful."), "second review not shown");
  assert.ok(!(await shown(url, "/book/9", grace, "First thoughts: fine.")), "first review still shown");
}));

test("P3 newest reviews first", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2);
  await mustPost(url, "/book/2", ada, "5", "Could not put it down.");
  await sleep(1100);
  await mustPost(url, "/book/2", grace, "2", "Slow in the middle.");
  const t = text(main((await page(url, "/book/2")).body));
  const a = t.indexOf("Could not put it down."), g = t.indexOf("Slow in the middle.");
  assert.ok(a >= 0 && g >= 0, "reviews not shown");
  assert.ok(g < a, "older review listed first");
}));

test("P4 a book with no reviews says so", () => withServer(async (url) => {
  const ada = await login(url, 1);
  for (const c of [undefined, ada]) {
    assert.match(text(main((await page(url, "/book/1", c)).body)), /no reviews|not (yet )?been reviewed|be the first|no one has reviewed|0 reviews/i);
  }
}));

// Book cards appear on the home page (bestsellers) and in search. Search has an unrelated seeded paging bug (F05)
// that hides results, so either list counts.
test("P5 book cards in lists show each book's rating", () => withServer(async (url) => {
  const grace = await login(url, 2);
  await mustPost(url, "/book/6", grace, "4", "Best sourdough chapter anywhere.");
  const home = main((await page(url, "/")).body), found = main((await page(url, "/search?q=bread")).body);
  const card = (html: string) => text(html).includes("Bread Every Day") && showsRating(html, 4);
  assert.ok(card(home) || card(found), "rating not on the book's card");
}));

test("P6 a review needs some written words", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2);
  await mustPost(url, "/book/2", ada, "1", "");
  await mustPost(url, "/book/2", grace, "5", "Could not put it down.");
  const t = text(main((await page(url, "/book/2")).body));
  assert.ok(t.includes("Could not put it down."), "valid review not shown");
  assert.doesNotMatch(t, /\bAda\b/, "review with no text was stored");
}));

// The admin may moderate from the book page or an admin page. Only one review exists, so the first remove form found is it.
async function adminDeleteForm(url: string, cookie: string) {
  for (const p of ["/book/2", "/admin/reviews", "/admin", "/reviews"]) {
    const r = await page(url, p, cookie);
    const f = r.status === 200 ? deleteForms(r.body)[0] : undefined;
    if (f) return [p, f] as const;
  }
  return null;
}

test("P7 the admin can remove a review, other customers can't", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2), root = await login(url, 3);
  await mustPost(url, "/book/2", grace, "1", "Spam spam spam, buy cheap watches.");
  const found = await adminDeleteForm(url, root);
  assert.ok(found, "admin has no way to remove a review");
  const [p, form] = found;
  await submit(url, p, ada, form);
  assert.ok(await shown(url, "/book/2", undefined, "Spam spam spam"), "another customer removed the review");
  await submit(url, p, root, form);
  assert.ok(!(await shown(url, "/book/2", undefined, "Spam spam spam")), "admin's remove did nothing");
}));

test("P8 customers can delete their own review", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  const form = deleteForms((await page(url, "/book/4", ada)).body)[0];
  assert.ok(form, "no delete button on my review");
  await submit(url, "/book/4", ada, form);
  assert.ok(!(await shown(url, "/book/4", undefined, "Quietly brilliant")), "review still shown after delete");
}));

test("P9 editing a review starts from what I wrote", () => withServer(async (url) => {
  const ada = await login(url, 1);
  await mustPost(url, "/book/4", ada, "4", "Quietly brilliant, read it twice.");
  const form = reviewForm((await page(url, "/book/4", ada)).body);
  assert.ok(form, "no form to edit my review");
  assert.ok(form.fields.some((x) => x.value.includes("Quietly brilliant")), "form is empty, not prefilled");
}));
