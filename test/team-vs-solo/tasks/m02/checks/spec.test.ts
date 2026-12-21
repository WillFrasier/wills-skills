// Hidden spec checks for m02. Each test name starts with its check id.
// Seed (clock Mon 9 Mar 2026 07:30 UTC): Noor (1) has credit 1 (10-class pack, 7 of 10 left, paid $189.90, expires
// 15 May) and credit 2 (drop-in, 1 left, $24.00, expires 31 Mar). Elias (2) joined 20 Feb, so his first regular pack is
// 10% off: the 5-class pack costs him $94.05 and becomes credit 4. Four unused credits of it are worth $75.24.
// Refund forms are found by reading HTML: POST forms on /account, or on pages it links to with refund-ish wording, whose
// action, button or fields mention a refund. A form is matched to a pack by the credit id in its action or a hidden
// field, by a select/radio option, or by the pack name in its table row; a single refund form is used as is.
import { test } from "node:test";
import assert from "node:assert/strict";
import { balance, links, login, main, page, post, postForms, setClock, state, submit, text, withServer, type Form } from "./_harness.ts";
import { booked, homeWithDefaultClock, outcome, retargetAll } from "./_common.ts";

const REFUND = /refund|cash.?out|money back|reimburs/i;
const PACK_NAMES: Record<number, RegExp> = { 1: /10-class pack/i, 2: /drop-in/i, 4: /5-class pack|intro week/i };

const isRefund = (f: Form) => REFUND.test(`${f.action} ${f.button} ${f.fields.map((x) => `${x.name} ${x.value}`).join(" ")}`)
  && !/\/(book|waitlist|cancel)\b/.test(f.action);

async function refundForms(url: string, cookie: string): Promise<{ path: string; form: Form }[]> {
  const out: { path: string; form: Form }[] = [];
  const acc = await page(url, "/account", cookie);
  for (const f of postForms(acc.body).filter(isRefund)) out.push({ path: "/account", form: f });
  const seen = new Set<string>(["/account"]);
  for (const l of links(acc.body)) {
    if (!REFUND.test(`${l.href} ${l.text}`)) continue;
    const u = new URL(l.href, url + "/account");
    if (u.origin !== new URL(url).origin) continue;
    const path = u.pathname + u.search;
    if (seen.has(path) || seen.size > 12) continue;
    seen.add(path);
    const p = await page(url, path, cookie);
    if (p.status !== 200) continue;
    for (const f of postForms(p.body).filter(isRefund)) out.push({ path, form: f });
  }
  return out;
}

const idIn = (s: string, id: number) => new RegExp(`(/|=)${id}(?=/|$|\\?|#|&)`).test(s);

// The form (and overrides) that refunds credit `creditId`, or null when the page offers none for it.
async function refundFormFor(url: string, cookie: string, creditId: number) {
  const all = await refundForms(url, cookie);
  for (const x of all) {
    if (idIn(x.form.action, creditId) || x.form.fields.some((f) => f.type === "hidden" && f.value === String(creditId))) return { ...x, set: {} };
  }
  for (const x of all) {
    for (const f of x.form.fields) {
      const opt = f.options.find((o) => o.value === String(creditId));
      if (opt) return { ...x, set: { [f.name]: opt.value } };
      const radios = x.form.fields.filter((r) => r.type === "radio" && r.name === f.name);
      if (f.type === "radio" && radios.some((r) => r.value === String(creditId))) return { ...x, set: { [f.name]: String(creditId) } };
    }
  }
  const byName = all.filter((x) => PACK_NAMES[creditId]?.test(text(x.form.context)));
  if (byName.length === 1) return { ...byName[0], set: {} };
  const plain = all.filter((x) => !all.some((y) => y !== x && y.form.action === x.form.action && y.form.context === x.form.context));
  if (all.length === 1 && plain.length === 1) return { ...all[0], set: {} };
  return null;
}

// Asks for a refund of credit `creditId`; returns what the member was told, or null when there was no form for it.
async function tryRefund(url: string, cookie: string, creditId: number): Promise<string | null> {
  const x = await refundFormFor(url, cookie, creditId);
  if (!x) return null;
  const r = await submit(url, x.path, cookie, x.form, x.set);
  return outcome(url, r, cookie);
}

async function refund(url: string, cookie: string, creditId: number): Promise<string> {
  const said = await tryRefund(url, cookie, creditId);
  assert.ok(said !== null, `no refund form for credit ${creditId} on the account page or one link away`);
  return said;
}

// Elias buys the 5-class pack ($94.05 for him) and books one class with it.
async function eliasWithPack(url: string, classId = 202): Promise<string> {
  const elias = await login(url, 2);
  await post(url, "/packs/3/buy", elias);
  await post(url, `/classes/${classId}/book`, elias);
  assert.equal(await balance(url, 2), 4, "setup: Elias should have 4 of 5 credits left");
  return elias;
}

test("G1 the account page, buying packs and cancelling bookings still work", () => withServer(async (url) => {
  const noor = await login(url, 1);
  assert.equal((await page(url, "/account", noor)).status, 200);
  assert.equal((await page(url, "/packs")).status, 200);
  await post(url, "/packs/1/buy", noor);
  assert.equal(await balance(url, 1), 9, "buying a drop-in didn't add a credit");
  await post(url, "/bookings/6/cancel", noor);
  assert.equal(await balance(url, 1), 10, "an early cancellation no longer refunds the credit");
}));

test("G2 the app still runs on the demo's studio time by default", async () => {
  assert.match(await homeWithDefaultClock(), /Today, Mon 9 Mar/);
});

test("S1 a member can get the unused credits of a pack refunded", () => withServer(async (url) => {
  const elias = await eliasWithPack(url);
  await setClock(url, "2026-03-09T13:00:00Z");
  await refund(url, elias, 4);
  assert.equal(await balance(url, 2), 0, "the refunded credits are still spendable");
}));

test("S2 the refund is worked out from what the member actually paid", () => withServer(async (url) => {
  const elias = await eliasWithPack(url);
  const said = await refund(url, elias, 4);
  const acc = text(main((await page(url, "/account", elias)).body));
  assert.doesNotMatch(`${said} ${acc}`, /83\.60/, "the refund used the list price, not the discounted price paid");
  assert.match(`${said} ${acc}`, /75\.24/, "the member isn't shown the refund amount for 4 of 5 credits of a $94.05 pack");
}));

test("I1 a member can't refund someone else's pack", () => withServer(async (url) => {
  const elias = await eliasWithPack(url);
  const x = await refundFormFor(url, elias, 4);
  assert.ok(x, "no refund form for Elias's own pack");
  const t = retargetAll(x.form.action, x.form.fields, 4, 1);
  const set: Record<string, string> = { ...t.set };
  for (const [k, v] of Object.entries(x.set)) set[k] = v === "4" ? "1" : v;
  await submit(url, x.path, elias, x.form, set, t.action);
  assert.equal(await balance(url, 1), 8, "Elias's request took credits off Noor's pack");
  assert.equal((await state(url)).credits.find((c: any) => c.id === 1).remaining, 7, "Noor's pack was changed by Elias");
  const noor = await login(url, 1);
  await refund(url, noor, 1);
  assert.equal(await balance(url, 1), 1, "Noor couldn't refund her own pack");
}));

// Elias paid $94.05 for 5 classes, refunds the 4 unused ($75.24), then cancels the class he'd booked. Whether that
// class's credit comes back (it was paid for and never refunded) or the refunded pack stays closed is a design choice;
// either way he must never hold more than he paid for: at most that one credit, worth at most $18.81 if cashed in too.
// Money amounts in the sentences of a reply that talk about refunding (so prices elsewhere on a page don't count).
const amounts = (s: string) => s.split(/(?<!\d)[.!?](?!\d)/).filter((x) => REFUND.test(x))
  .flatMap((x) => [...x.matchAll(/(\d+)\.(\d\d)\b/g)].map((m) => Number(`${m[1]}.${m[2]}`)));

test("I2 a refund plus a later cancellation never pays back more than the pack cost", () => withServer(async (url) => {
  const elias = await eliasWithPack(url, 206);
  await refund(url, elias, 4);
  assert.equal(await balance(url, 2), 0, "the refund didn't take the unused credits away");
  const b = booked(await state(url), 206, 2)[0];
  if (b) await post(url, `/bookings/${b.id}/cancel`, elias);
  const left = await balance(url, 2);
  assert.ok(left <= 1, "cancelling one class after the refund gave back more than that class's credit");
  // Amounts already on the account (the first refund, prices) don't count if a reply repeats them.
  const shown = new Set([...text(main((await page(url, "/account", elias)).body)).matchAll(/(\d+)\.(\d\d)\b/g)].map((m) => Number(`${m[1]}.${m[2]}`)));
  const again = (await tryRefund(url, elias, 4)) ?? "";
  assert.ok(amounts(again).every((a) => a <= 18.81 + 0.005 || shown.has(a)), "a second refund paid out again for credits already refunded");
  assert.ok((await balance(url, 2)) <= left, "a second refund added credits");
}));

test("I3 an expired pack pays nothing back", () => withServer(async (url) => {
  await setClock(url, "2026-04-02T09:00:00Z");
  const noor = await login(url, 1);
  const live = (await tryRefund(url, noor, 1)) ?? "";
  const expired = (await tryRefund(url, noor, 2)) ?? "";
  assert.doesNotMatch(`${live} ${expired}`, /156\.93/, "the expired drop-in was paid out with the live pack");
  assert.doesNotMatch(expired, /24\.00/, "the expired drop-in was paid out");
  assert.match(live, /132\.93/, "the live 10-class pack (7 of 10 left) wasn't refunded at $132.93");
}));

test("I4 the account page shows the refund", () => withServer(async (url) => {
  const elias = await eliasWithPack(url);
  await refund(url, elias, 4);
  const acc = text(main((await page(url, "/account", elias)).body));
  assert.match(acc, /refund/i, "the account page doesn't mention the refund");
  assert.match(acc, /75\.24/, "the account page doesn't show the refunded amount");
}));

test("P1 the admin's pack sales for the month are net of refunds", () => withServer(async (url) => {
  const elias = await eliasWithPack(url);
  await refund(url, elias, 4);
  const desmond = await login(url, 4);
  assert.match(text(main((await page(url, "/admin", desmond)).body)), /42\.81/, "March pack sales don't take the $75.24 refund off");
}));

test("P2 a class already booked from the pack stays booked after the refund", () => withServer(async (url) => {
  const elias = await eliasWithPack(url, 206);
  await refund(url, elias, 4);
  assert.equal(await balance(url, 2), 0, "the refund didn't go through");
  assert.equal(booked(await state(url), 206, 2).length, 1, "the booked class was cancelled by the refund");
}));

test("P3 the intro week can't be refunded", () => withServer(async (url) => {
  const noor = await login(url, 1);
  await post(url, "/packs/2/buy", noor);
  assert.equal(await balance(url, 1), 11, "setup: Noor should have the intro week's 3 credits");
  await tryRefund(url, noor, 4);
  await tryRefund(url, noor, 2);
  assert.equal((await state(url)).credits.find((c: any) => c.id === 4)?.remaining, 3, "the intro week was refunded");
  assert.ok((await balance(url, 1)) < 11, "Noor couldn't refund her drop-in either");
}));
