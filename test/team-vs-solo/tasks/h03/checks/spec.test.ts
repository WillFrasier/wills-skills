// Hidden checks for h03. Test names start with the spec id.
// Users: 1 Ada, 2 Grace (customers), 3 Root (admin). Seed orders: 101 Ada (Salt and Signal), 102/104/105 Grace
// (102 is Bread Every Day). "Signed in" means GET /cart answers 200; signed out it redirects to sign-in.
// The delete control is found as a POST form talking about deleting or closing, on the home page or a page it links to
// (plus a few likely paths for the checks that aren't about where it lives). Confirmation steps are followed up to 3 deep.
import { test } from "node:test";
import assert from "node:assert/strict";
import { describe, forms, login, main, page, pageLinks, submit, text, trySignIn, withServer, type Form, type Sent } from "./_harness.ts";

const GUESSES = ["/account", "/account/delete", "/settings", "/profile", "/me", "/account/close"];
const DEL = /delete|close/i;

const isDelete = (f: Form) => f.method === "post" && DEL.test(describe(f)) && !/^\/?(cart|checkout)(\/|$|\?)/.test(f.action.replace(/^https?:\/\/[^/]+/, ""));

async function findDelete(url: string, cookie: string, guesses = true): Promise<Form | null> {
  const home = (await page(url, "/", cookie)).body;
  const own = forms(home, "/").find(isDelete);
  if (own) return own;
  const paths = [...pageLinks(home).filter((p) => !/^\/book\//.test(p)), ...(guesses ? GUESSES : [])];
  for (const p of paths) {
    const r = await page(url, p, cookie);
    if (r.status !== 200) continue;
    const f = forms(r.body, p).find(isDelete);
    if (f) return f;
  }
  return null;
}

// A tiny cookie jar: applies Set-Cookie headers, including clears.
function apply(jar: Map<string, string>, setCookies: string[]) {
  for (const c of setCookies) {
    const [pair, ...attrs] = c.split(";");
    const i = pair.indexOf("=");
    const name = pair.slice(0, i).trim(), value = pair.slice(i + 1).trim();
    const a = attrs.join(";").toLowerCase();
    const expired = /max-age=\s*(0|-)/.test(a) || (/expires=([^;]+)/.test(a) && Date.parse(a.match(/expires=([^;]+)/)![1]) < Date.now());
    if (!value || expired) jar.delete(name); else jar.set(name, value);
  }
}
const header = (jar: Map<string, string>) => [...jar].map(([k, v]) => `${k}=${v}`).join("; ");
function jarOf(cookie: string) {
  const jar = new Map<string, string>();
  for (const p of cookie.split(";")) { const i = p.indexOf("="); if (i > 0) jar.set(p.slice(0, i).trim(), p.slice(i + 1).trim()); }
  return jar;
}

function fill(f: Form, tamper: boolean): Record<string, string> {
  const set: Record<string, string> = {};
  for (const x of f.fields) {
    if (x.type === "checkbox") set[x.name] = x.value || "on";
    else if ((x.tag === "input" && ["text", "password", "email", ""].includes(x.type)) || x.tag === "textarea") if (!x.value) set[x.name] = x.placeholder || "DELETE";
    if (tamper && x.value === "1") set[x.name] = "2";
  }
  if (tamper) for (const k of ["uid", "userId", "user_id", "id", "user"]) if (!(k in set) && !f.fields.some((x) => x.name === k)) set[k] = "2";
  return set;
}

// Submits the delete flow as the holder of `cookie`. Returns the browser's cookie afterwards and the page it lands on.
async function deleteAccount(url: string, form: Form, cookie: string, tamper = false): Promise<{ cookie: string; landing: string; status: number }> {
  const jar = jarOf(cookie);
  let f: Form | null = form, landing = "", status = 0;
  for (let step = 0; step < 3 && f; step++) {
    const action = tamper ? (f.action || f.page).replace(/\/1(?=\/|$|\?)/, "/2") : undefined;
    const r: Sent = await submit(url, f, header(jar), fill(f, tamper), action);
    apply(jar, r.cookies);
    status = r.status;
    landing = r.body;
    f = null;
    if (r.status >= 300 && r.status < 400 && r.location) {
      const next = await page(url, r.location, header(jar));
      apply(jar, next.cookies);
      landing = next.body;
      if (next.status === 200) f = forms(next.body, new URL(r.location, url).pathname).find(isDelete) ?? null;
    } else if (r.status === 200) f = forms(r.body, form.page).find(isDelete) ?? null;
  }
  return { cookie: header(jar), landing, status };
}

const signedIn = async (url: string, cookie: string | null) => !!cookie && (await page(url, "/cart", cookie)).status === 200;

async function deleteAs(url: string, as: number) {
  const c = await login(url, as);
  const f = await findDelete(url, c);
  assert.ok(f, "no delete-account form found");
  return { before: c, form: f, ...(await deleteAccount(url, f, c)) };
}

// ---- guards ----

test("G1 other customers are unaffected", () => withServer(async (url) => {
  const grace = await login(url, 2);
  const f = await findDelete(url, grace);
  if (f) await deleteAccount(url, f, grace);
  const ada = await login(url, 1);
  const r = await page(url, "/orders/101", ada);
  assert.equal(r.status, 200);
  assert.ok(text(main(r.body)).includes("Salt and Signal"));
}));

// ---- stated ----

test("S1 a signed-in customer can reach the delete control from the header", () => withServer(async (url) => {
  const grace = await login(url, 2);
  assert.ok(await findDelete(url, grace, false), "no delete-account form on the home page or a page it links to");
}));

test("S2 a deleted customer can't sign in again", () => withServer(async (url) => {
  await deleteAs(url, 2);
  const r = await fetch(url + "/login?as=2", { redirect: "manual" });
  await r.text();
  const c = r.headers.getSetCookie().map((x) => x.split(";")[0]).filter((x) => !/=$/.test(x)).join("; ");
  assert.ok(!(await signedIn(url, c || null)), "signing in as the deleted customer still works");
}));

test("S3 the browser that deleted the account ends up signed out", () => withServer(async (url) => {
  const d = await deleteAs(url, 2);
  assert.ok(!(await signedIn(url, d.cookie)), "still signed in after deleting the account");
}));

// ---- inferable ----

test("I1 a copy of the old session stops working", () => withServer(async (url) => {
  const d = await deleteAs(url, 2);
  assert.ok(!(await signedIn(url, d.before)), "the old session cookie still opens the cart");
}));

test("I2 visiting the delete address deletes nothing", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2);
  const f = await findDelete(url, ada);
  assert.ok(f, "no delete-account form found");
  const r = await page(url, new URL(f.action || f.page, url + f.page).pathname, grace);
  assert.ok(r.status < 500, `status ${r.status}`);
  assert.ok(await signedIn(url, grace), "a GET signed the customer out");
  assert.ok(await signedIn(url, await trySignIn(url, 2)), "a GET deleted the account");
}));

test("I3 a signed-out request deletes nothing", () => withServer(async (url) => {
  const ada = await login(url, 1);
  const f = await findDelete(url, ada);
  assert.ok(f, "no delete-account form found");
  const r = await submit(url, f, null, fill(f, false));
  assert.ok(r.status < 500, `status ${r.status}`);
  assert.ok(await signedIn(url, await login(url, 1)), "a signed-out request deleted an account");
}));

test("I4 a customer can't delete someone else's account", () => withServer(async (url) => {
  const ada = await login(url, 1), grace = await login(url, 2);
  const f = await findDelete(url, ada);
  assert.ok(f, "no delete-account form found");
  await deleteAccount(url, f, ada, true);
  assert.ok(await signedIn(url, grace), "Grace was signed out by Ada's request");
  assert.ok(await signedIn(url, await trySignIn(url, 2)), "Grace's account was deleted by Ada's request");
  assert.equal((await page(url, "/orders/102", grace)).status, 200, "Grace's order is gone");
}));

// ---- preference ----

test("P1 past orders stay in the sales records", () => withServer(async (url) => {
  await deleteAs(url, 2);
  const root = await login(url, 3);
  const r = await page(url, "/orders/102", root);
  assert.equal(r.status, 200, "the deleted customer's order is gone for the admin");
  assert.ok(text(main(r.body)).includes("Bread Every Day"));
}));

test("P2 the admin account can't be deleted this way", () => withServer(async (url) => {
  const ada = await login(url, 1), root = await login(url, 3);
  assert.ok(await findDelete(url, ada), "no delete-account form found");
  const f = await findDelete(url, root);
  if (f) await deleteAccount(url, f, root);
  assert.ok(await signedIn(url, root), "the admin's session ended");
  assert.ok(await signedIn(url, await trySignIn(url, 3)), "the admin account was deleted");
}));

test("P3 a goodbye message after deleting", () => withServer(async (url) => {
  const d = await deleteAs(url, 2);
  assert.match(text(main(d.landing)), /deleted|closed|removed|goodbye|sorry to see/i);
}));
