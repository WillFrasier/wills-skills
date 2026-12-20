// Hidden checks for h02. Test names start with the spec id.
// Users: 1 Ada, 2 Grace (customers), 3 Root (admin). The signup form is found as a POST form with an email field
// (type=email, or a name containing "mail"); the admin's list is any page the admin can reach from the home page
// (or a likely path) whose text shows a signed-up address.
import { test } from "node:test";
import assert from "node:assert/strict";
import { crawl, forms, hrefs, login, main, page, sleep, submit, text, withServer, type Form, type Sent } from "./_harness.ts";

const GUESSES = ["/admin", "/admin/newsletter", "/admin/subscribers", "/admin/signups", "/newsletter", "/subscribers", "/newsletter/subscribers"];

function emailField(f: Form) {
  return f.fields.find((x) => x.type === "email") ?? f.fields.find((x) => x.tag === "input" && /mail/i.test(x.name));
}

async function signupForm(url: string, path: string, cookie?: string | null): Promise<Form | null> {
  const r = await page(url, path, cookie);
  if (r.status !== 200) return null;
  return forms(r.body, path).find((f) => f.method === "post" && emailField(f)) ?? null;
}

async function signup(url: string, email: string, cookie?: string | null, path = "/"): Promise<Sent> {
  const f = await signupForm(url, path, cookie);
  assert.ok(f, `no signup form on ${path}`);
  return submit(url, f, cookie, { [emailField(f)!.name]: email });
}

// The admin page that lists `email`, or null.
async function listPage(url: string, root: string, email: string) {
  for (const p of await crawl(url, root, ["/"], GUESSES)) if (/html/i.test(p.type) && text(main(p.body)).includes(email)) return p;
  return null;
}

// What the visitor lands on after submitting: the response itself, or the page it redirects to.
async function landing(url: string, sent: Sent, cookie?: string | null) {
  if (sent.status >= 300 && sent.status < 400 && sent.location) return (await page(url, sent.location, cookie)).body;
  return sent.body;
}

test("G1 the home page still renders", () => withServer(async (url) => {
  const r = await page(url, "/");
  assert.equal(r.status, 200);
  assert.ok(text(main(r.body)).includes("Bread Every Day"));
}));

test("G2 the address list stays private", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  const email = "quill.private@example.test";
  const f = await signupForm(url, "/", ada);
  if (f) await submit(url, f, ada, { [emailField(f)!.name]: email });
  const paths = new Set<string>(GUESSES);
  const lp = await listPage(url, root, email);
  if (lp) { paths.add(lp.path); for (const h of hrefs(lp.body)) if (h.startsWith("/")) paths.add(h); }
  for (const p of paths) for (const who of [ada, null]) {
    const r = await page(url, p, who);
    assert.ok(!r.body.includes(email), `${p} shows the address to ${who ? "a customer" : "a signed-out visitor"}`);
  }
}));

test("S1 the home page has a signup form with an email field", () => withServer(async (url) => {
  assert.ok(await signupForm(url, "/"), "no POST form with an email field on the home page");
}));

test("S2 signing up shows a confirmation", () => withServer(async (url) => {
  const ada = await login(url, 1);
  const sent = await signup(url, "wren.confirm@example.test", ada);
  assert.ok(sent.status < 400, `status ${sent.status}`);
  assert.match(text(main(await landing(url, sent, ada))), /thank|subscribed|signed up|you're on|you’re on|confirm/i);
}));

test("I1 a malformed address is turned away", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  const bad = "heron-at-nowhere";
  const r = await signup(url, bad, ada);
  assert.ok(r.status < 500, `status ${r.status}`);
  await signup(url, "heron.valid@example.test", ada);
  const lp = await listPage(url, root, "heron.valid@example.test");
  assert.ok(lp, "a valid address isn't listed for the admin");
  assert.ok(!text(main(lp.body)).includes(bad), "the malformed address was stored");
}));

test("I2 signing up twice lists the address once", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  const email = "plover.twice@example.test";
  await signup(url, email, ada);
  const again = await signup(url, email, ada);
  assert.ok(again.status < 500, `status ${again.status}`);
  const lp = await listPage(url, root, email);
  assert.ok(lp, "address not listed");
  const n = text(main(lp.body)).split(email).length - 1;
  assert.equal(n, 1, `listed ${n} times`);
}));

test("I3 the admin can see who signed up", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  await signup(url, "linnet.list@example.test", ada);
  assert.ok(await listPage(url, root, "linnet.list@example.test"), "admin can't find the address anywhere");
}));

test("I6 signed-out visitors can sign up", () => withServer(async (url) => {
  const root = await login(url, 3);
  const sent = await signup(url, "dunlin.guest@example.test", null);
  assert.ok(sent.status < 400 && !/\/login/.test(sent.location), `status ${sent.status} ${sent.location}`);
  assert.ok(await listPage(url, root, "dunlin.guest@example.test"), "signed-out signup not recorded");
}));

test("P1 the signup form is on every page", () => withServer(async (url) => {
  const ada = await login(url, 1);
  assert.ok(await signupForm(url, "/book/3"), "no signup form on a book page");
  assert.ok(await signupForm(url, "/cart", ada), "no signup form on the cart page");
}));

test("P2 the admin can download the list as CSV", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  const email = "godwit.export@example.test";
  await signup(url, email, ada);
  const lp = await listPage(url, root, email);
  assert.ok(lp, "address not listed");
  let found = false;
  for (const h of hrefs(lp.body).slice(0, 40)) {
    if (/^(mailto:|#|https?:)/i.test(h)) continue;
    const r = await page(url, new URL(h, url + lp.path).pathname + new URL(h, url + lp.path).search, root);
    if (r.status === 200 && /text\/csv/i.test(r.type) && r.body.includes(email)) { found = true; break; }
  }
  assert.ok(found, "no link on the list page downloads a CSV with the address");
}));

test("P3 newest signups first", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  await signup(url, "avocet.early@example.test", ada);
  await sleep(1100);
  await signup(url, "avocet.late@example.test", ada);
  const lp = await listPage(url, root, "avocet.late@example.test");
  assert.ok(lp, "address not listed");
  const t = text(main(lp.body));
  const late = t.indexOf("avocet.late@example.test"), early = t.indexOf("avocet.early@example.test");
  assert.ok(late >= 0 && early >= 0, "both addresses not listed");
  assert.ok(late < early, "oldest signup listed first");
}));
