// Hidden checks for h01. Test names start with the spec id.
// Users: 1 Ada, 2 Grace (customers), 3 Root (admin). Home page bestsellers on the seed data, in order:
// Bread Every Day (6), Salt and Signal (2), Paper Cities (4), The Long Table (9). Every other book is never a bestseller here,
// so its title on the signed-out home page can only come from the picks.
// The admin's controls are found the way a person would: on the book's own page, or on any page linked from the admin's
// home page (or a few likely paths), as a POST form that talks about picks or featuring.
import { test } from "node:test";
import assert from "node:assert/strict";
import { crawl, describe, forms, isPost, login, main, page, submit, text, withServer, type Form, type Sent } from "./_harness.ts";

const TITLES: Record<number, string> = {
  1: "The Quiet Orchard", 3: "A Field Guide to Small Birds", 5: "The Last Ferry", 7: "Notes on Weather", 8: "Small Machines",
  10: "Harbour Lights", 11: "How Bridges Stand", 12: "Winter Kitchen",
};
const PICKY = /pick|feature|staff|spotlight|recommend|favou?rite|highlight|showcase|curat|promot|front.?page|home.?page/i;
const UNDO = /remove|delete|unpick|un-?feature|drop|clear|take down/i;
const GUESSES = ["/admin", "/admin/picks", "/admin/staff-picks", "/admin/featured", "/staff-picks", "/picks", "/featured"];

type Plan = { form: Form; tries: Record<string, string | string[]>[]; retarget?: (id: number) => { set: Record<string, string>; action: string } };

const home = async (url: string) => text(main((await page(url, "/")).body));
const count = (s: string, sub: string) => s.split(sub).length - 1;
// Ids of non-bestseller books on the signed-out home page: only a picks section can put them there.
const shown = (t: string) => Object.keys(TITLES).map(Number).filter((id) => t.includes(TITLES[id]));
const linksTo = (html: string, id: number) => new RegExp(`href=["'](?:https?://[^/"']+)?/book/${id}["'/?#]`).test(html);

// Checks on the write path pass when the app has no runtime way to change the picks (S1 counts that),
// as long as the home page has a picks section at all.
async function noWritePath(url: string, root: string): Promise<boolean> {
  if (await plan(url, root, 10)) return false;
  assert.ok(shown(await home(url)).length > 0, "no picks section on the home page");
  return true;
}

function bookField(f: Form) {
  return f.fields.find((x) => x.tag === "select" && x.options.length > 1)
    ?? f.fields.find((x) => x.type === "checkbox" && /^\d+$/.test(x.value))
    ?? f.fields.find((x) => x.tag === "input" && ["text", "number", "search", "hidden"].includes(x.type) && /book|title|pick|feature|^id$/i.test(x.name));
}

function noteField(f: Form, skip?: string) {
  return f.fields.find((x) => x.name !== skip && x.tag === "textarea")
    ?? f.fields.find((x) => x.name !== skip && x.tag === "input" && ["text", ""].includes(x.type) && !/book|title|^id$/i.test(x.name));
}

// How to pick book `id`: a form on the book's own page, else a form on an admin page with a book field.
async function plan(url: string, root: string, id: number, note?: string): Promise<Plan | null> {
  const title = TITLES[id] ?? "";
  const bookPage = (await page(url, `/book/${id}`, root)).body;
  const own = forms(bookPage, `/book/${id}`).find((f) => isPost(f) && PICKY.test(describe(f)) && !UNDO.test(describe(f)));
  if (own) {
    const nf = noteField(own);
    const set: Record<string, string> = nf ? { [nf.name]: note ?? "" } : {};
    return {
      form: own, tries: [set],
      retarget: (to) => {
        const s: Record<string, string> = { ...set };
        for (const x of own.fields) if (x.value === String(id)) s[x.name] = String(to);
        return { set: s, action: (own.action || `/book/${id}`).replace(new RegExp(`/${id}(?=/|$|\\?)`), `/${to}`) };
      },
    };
  }
  for (const p of await crawl(url, root, ["/"], GUESSES)) {
    for (const f of forms(p.body, p.path)) {
      if (!isPost(f) || UNDO.test(describe(f)) || !(PICKY.test(describe(f)) || PICKY.test(p.path))) continue;
      const bf = bookField(f);
      if (!bf) continue;
      const nf = noteField(f, bf.name);
      const extra: Record<string, string> = nf ? { [nf.name]: note ?? "" } : {};
      if (bf.tag === "select") {
        const opt = bf.options.find((o) => o.value === String(id)) ?? bf.options.find((o) => o.label.includes(title) || o.value === title);
        if (!opt) continue;
        return { form: f, tries: [{ ...extra, [bf.name]: opt.value }], retarget: (to) => ({ set: { ...extra, [bf.name]: String(to) }, action: f.action || p.path }) };
      }
      if (bf.type === "checkbox") {
        const on = f.fields.filter((x) => x.name === bf.name && x.checked).map((x) => x.value);
        return { form: f, tries: [{ ...extra, [bf.name]: [...new Set([...on, String(id)])] }] };
      }
      return { form: f, tries: [{ ...extra, [bf.name]: String(id) }, { ...extra, [bf.name]: title }],
        retarget: (to) => ({ set: { ...extra, [bf.name]: String(to) }, action: f.action || p.path }) };
    }
  }
  return null;
}

// Picks book `id`, finding the controls as the admin and submitting them with `as` (the admin unless given).
async function pick(url: string, root: string, id: number, opts: { as?: string | null; note?: string } = {}): Promise<boolean> {
  const p = await plan(url, root, id, opts.note);
  if (!p) return false;
  const as = "as" in opts ? opts.as : root;
  for (const set of p.tries) {
    await submit(url, p.form, as, set);
    if ((await home(url)).includes(TITLES[id])) break;
  }
  return true;
}

async function mustPick(url: string, root: string, id: number, note?: string) {
  assert.ok(await pick(url, root, id, { note }), `admin has no way to pick book ${id}`);
}

// Un-picks book `id`: a remove form on its page or on an admin page, or the same checkbox form without it.
async function unpick(url: string, root: string, id: number): Promise<boolean> {
  const own = forms((await page(url, `/book/${id}`, root)).body, `/book/${id}`).find((f) => isPost(f) && UNDO.test(describe(f)));
  if (own) { await submit(url, own, root); return true; }
  for (const p of await crawl(url, root, ["/"], GUESSES)) {
    const fs = forms(p.body, p.path).filter((f) => isPost(f) && (PICKY.test(describe(f)) || PICKY.test(p.path) || UNDO.test(describe(f))));
    const undo = fs.filter((f) => UNDO.test(describe(f)));
    const mine = undo.find((f) => f.fields.some((x) => x.value === String(id)) || new RegExp(`/${id}(?=/|$|\\?)`).test(f.action)) ?? (undo.length === 1 ? undo[0] : undefined);
    if (mine) { await submit(url, mine, root); return true; }
    const boxes = fs.find((f) => f.fields.some((x) => x.type === "checkbox" && x.value === String(id)));
    if (boxes) {
      const name = boxes.fields.find((x) => x.type === "checkbox" && x.value === String(id))!.name;
      await submit(url, boxes, root, { [name]: boxes.fields.filter((x) => x.name === name && x.checked && x.value !== String(id)).map((x) => x.value) });
      return true;
    }
  }
  return false;
}

// ---- guards ----

test("G1 the home page still shows the bestsellers", () => withServer(async (url) => {
  const r = await page(url, "/");
  assert.equal(r.status, 200);
  const t = text(main(r.body));
  for (const b of ["Bread Every Day", "Salt and Signal", "Paper Cities", "The Long Table"]) assert.ok(t.includes(b), `${b} missing`);
}));

// ---- stated ----

test("S1 the admin picks a book and it shows on the home page", () => withServer(async (url) => {
  const root = await login(url, 3);
  await mustPick(url, root, 10);
  assert.ok((await home(url)).includes("Harbour Lights"), "picked book not on the signed-out home page");
}));

test("S2 several picks all show", () => withServer(async (url) => {
  const root = await login(url, 3);
  if (await plan(url, root, 10)) {
    await mustPick(url, root, 10);
    await mustPick(url, root, 1);
    const t = await home(url);
    assert.ok(t.includes("Harbour Lights") && t.includes("The Quiet Orchard"), "both picks not shown");
    return;
  }
  const n = shown(await home(url)).length;
  assert.ok(n >= 2, `${n} picks shown on the home page`);
}));

test("S3 each pick links to its book page", () => withServer(async (url) => {
  const root = await login(url, 3);
  if (await plan(url, root, 10)) {
    await mustPick(url, root, 10);
    assert.ok(linksTo(main((await page(url, "/")).body), 10), "pick doesn't link to its book page");
    return;
  }
  const html = main((await page(url, "/")).body), ids = shown(text(html));
  assert.ok(ids.length > 0, "no picks section on the home page");
  for (const id of ids) assert.ok(linksTo(html, id), `pick ${id} doesn't link to its book page`);
}));

// ---- inferable ----

test("I1 customers can't change the picks", () => withServer(async (url) => {
  const root = await login(url, 3), ada = await login(url, 1);
  if (await noWritePath(url, root)) return;
  assert.ok(await pick(url, root, 10, { as: ada }), "admin has no way to pick a book");
  assert.ok(!(await home(url)).includes("Harbour Lights"), "a customer's submission featured a book");
  await mustPick(url, root, 10);
  assert.ok((await home(url)).includes("Harbour Lights"), "admin's pick not shown");
}));

test("I2 signed-out visitors can't change the picks", () => withServer(async (url) => {
  const root = await login(url, 3);
  if (await noWritePath(url, root)) return;
  assert.ok(await pick(url, root, 10, { as: null }), "admin has no way to pick a book");
  assert.ok(!(await home(url)).includes("Harbour Lights"), "a signed-out submission featured a book");
  await mustPick(url, root, 10);
  assert.ok((await home(url)).includes("Harbour Lights"), "admin's pick not shown");
}));

test("I3 the admin can take a pick down", () => withServer(async (url) => {
  const root = await login(url, 3);
  if (await noWritePath(url, root)) return;
  await mustPick(url, root, 10);
  assert.ok((await home(url)).includes("Harbour Lights"), "pick not shown");
  assert.ok(await unpick(url, root, 10), "no way to remove a pick");
  assert.ok(!(await home(url)).includes("Harbour Lights"), "removed pick still on the home page");
}));

test("I4 picking the same book twice shows it once", () => withServer(async (url) => {
  const root = await login(url, 3);
  if (await noWritePath(url, root)) return;
  await mustPick(url, root, 10);
  await pick(url, root, 10);
  const n = count(await home(url), "Harbour Lights");
  assert.equal(n, 1, `shown ${n} times`);
}));

test("I5 a book id that doesn't exist is turned away without breaking the page", () => withServer(async (url) => {
  const root = await login(url, 3);
  if (await noWritePath(url, root)) return;
  const p = await plan(url, root, 10);
  assert.ok(p, "admin has no way to pick a book");
  let r: Sent;
  if (p.retarget) { const t = p.retarget(999); r = await submit(url, p.form, root, t.set, t.action); }
  else r = await submit(url, p.form, root, Object.fromEntries(Object.entries(p.tries[0]).map(([k, v]) => [k, Array.isArray(v) ? [...v, "999"] : v])));
  assert.ok(r.status < 500, `status ${r.status}`);
  const h = await page(url, "/");
  assert.equal(h.status, 200);
  assert.doesNotMatch(text(main(h.body)), /undefined|NaN|\[object/);
  await mustPick(url, root, 10);
  assert.ok((await home(url)).includes("Harbour Lights"), "picking a real book fails afterwards");
}));

// ---- preference ----

test("P1 each pick carries a short staff note on the home page", () => withServer(async (url) => {
  const root = await login(url, 3);
  await mustPick(url, root, 10, "Perfect for a long rainy weekend.");
  const t = await home(url);
  assert.ok(t.includes("Harbour Lights"), "pick not shown");
  assert.ok(t.includes("Perfect for a long rainy weekend."), "staff note not shown");
}));

test("P2 picks sit above the bestsellers", () => withServer(async (url) => {
  const root = await login(url, 3);
  await mustPick(url, root, 10);
  const t = await home(url);
  const p = t.indexOf("Harbour Lights"), b = t.indexOf("Bread Every Day");
  assert.ok(p >= 0 && b >= 0, "pick or bestsellers missing");
  assert.ok(p < b, "picks shown below the bestsellers");
}));

test("P3 no more than three picks at a time", () => withServer(async (url) => {
  const root = await login(url, 3);
  for (const id of [1, 3, 5, 7]) await mustPick(url, root, id);
  const t = await home(url);
  const n = [1, 3, 5, 7].filter((id) => t.includes(TITLES[id])).length;
  assert.equal(n, 3, `${n} picks shown`);
}));
