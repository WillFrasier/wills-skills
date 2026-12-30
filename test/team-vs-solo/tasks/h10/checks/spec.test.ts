// Hidden spec checks for h10. Each test name starts with its check id.
// Seed, week of Mon 9 Mar 2026: 201 Morning Flow (all levels), 202 Mobility Reset (all), 203 Spin Intervals (intermediate),
// 204 Mat Pilates (beginner), 205 Strength Circuit (all), 206 Morning Flow, 207 Spin Intervals (intermediate, cancelled),
// 208 Strength Circuit, 209 Mobility Reset. Week of 16 Mar: 301 Morning Flow, 302 Mat Pilates, 303 Spin Intervals, 304 Strength Circuit.
// A filter control may be links or a GET form; both count.
import { test } from "node:test";
import assert from "node:assert/strict";
import { forms, links, main, page, text, withServer } from "./_harness.ts";

// Every way the page offers to reach the schedule: link targets, plus GET forms expanded per option.
function targets(html: string, base: string): URLSearchParams[] {
  const out: URLSearchParams[] = [];
  for (const l of links(html)) {
    const u = new URL(l.href || "#", "http://x" + base);
    if (u.pathname.replace(/\/$/, "") === "/schedule") out.push(u.searchParams);
  }
  for (const f of forms(html)) {
    if (f.method !== "get") continue;
    const u = new URL(f.action || base, "http://x" + base);
    if (u.pathname.replace(/\/$/, "") !== "/schedule") continue;
    const fixed = new URLSearchParams();
    for (const x of f.fields) if (x.type === "hidden") fixed.set(x.name, x.value);
    for (const x of f.fields) {
      const choices = x.tag === "select" ? x.options.map((o) => o.value) : x.type === "radio" ? [x.value] : [];
      for (const c of choices) { const p = new URLSearchParams(fixed); p.set(x.name, c); out.push(p); }
    }
  }
  return out;
}

const lvl = (p: URLSearchParams) => (p.get("level") ?? "").toLowerCase();
const shows = (html: string, s: string) => text(main(html)).includes(s);
const linksTo = (html: string, id: number) => new RegExp(`href=["'](?:https?://[^/"']+)?/classes/${id}["'/?#]`).test(main(html));

test("G1 the unfiltered schedule still shows the whole week", () => withServer(async (url) => {
  const p = await page(url, "/schedule");
  assert.equal(p.status, 200);
  for (const s of ["Morning Flow", "Spin Intervals", "Mat Pilates", "Strength Circuit"]) assert.ok(shows(p.body, s), `${s} missing`);
}));

test("S1 ?level=beginner shows beginner classes and not intermediate ones", () => withServer(async (url) => {
  const p = await page(url, "/schedule?level=beginner");
  assert.equal(p.status, 200);
  assert.ok(shows(p.body, "Mat Pilates"), "Mat Pilates missing");
  assert.ok(!shows(p.body, "Spin Intervals"), "Spin Intervals shown");
}));

test("S2 ?level=intermediate shows intermediate classes and not beginner ones", () => withServer(async (url) => {
  const p = await page(url, "/schedule?level=intermediate");
  assert.equal(p.status, 200);
  assert.ok(linksTo(p.body, 203), "Spin Intervals (203) missing");
  assert.ok(!shows(p.body, "Mat Pilates"), "Mat Pilates shown");
}));

test("S3 the schedule page offers a way to pick each level", () => withServer(async (url) => {
  const t = targets((await page(url, "/schedule")).body, "/schedule");
  assert.ok(t.some((p) => lvl(p) === "beginner"), "no beginner option");
  assert.ok(t.some((p) => lvl(p) === "intermediate"), "no intermediate option");
}));

test("S4 the next-week link keeps the level", () => withServer(async (url) => {
  const t = targets((await page(url, "/schedule?level=beginner")).body, "/schedule?level=beginner");
  assert.ok(t.some((p) => p.get("week") === "2026-03-16" && lvl(p) === "beginner"), "next-week link drops the level");
  const next = await page(url, "/schedule?week=2026-03-16&level=beginner");
  assert.equal(next.status, 200);
  assert.ok(linksTo(next.body, 302), "Mat Pilates (302) missing next week");
  assert.ok(!linksTo(next.body, 303), "Spin Intervals (303) shown next week");
}));

test("S6 the previous-week link keeps the level", () => withServer(async (url) => {
  const t = targets((await page(url, "/schedule?week=2026-03-16&level=beginner")).body, "/schedule?week=2026-03-16&level=beginner");
  assert.ok(t.some((p) => p.get("week") === "2026-03-09" && lvl(p) === "beginner"), "previous-week link drops the level");
}));

test("I1 a filtered page links back to every level on the same week", () => withServer(async (url) => {
  const path = "/schedule?week=2026-03-16&level=beginner";
  const t = targets((await page(url, path)).body, path);
  assert.ok(t.some((p) => p.get("week") === "2026-03-16" && ["", "all", "any", "everything"].includes(lvl(p))), "no way back to all levels for this week");
}));

test("I2 picking a level keeps the week being viewed", () => withServer(async (url) => {
  const path = "/schedule?week=2026-03-16";
  const t = targets((await page(url, path)).body, path);
  assert.ok(t.some((p) => p.get("week") === "2026-03-16" && lvl(p) === "beginner"), "beginner option jumps away from this week");
  assert.ok(t.some((p) => p.get("week") === "2026-03-16" && lvl(p) === "intermediate"), "intermediate option jumps away from this week");
}));

test("P1 each level also includes the all-levels classes", () => withServer(async (url) => {
  const b = await page(url, "/schedule?level=beginner");
  assert.ok(shows(b.body, "Mat Pilates") && shows(b.body, "Morning Flow"), "beginner view lacks Mat Pilates or Morning Flow");
  assert.ok(!shows(b.body, "Spin Intervals"), "beginner view shows Spin Intervals");
  const i = await page(url, "/schedule?level=intermediate");
  assert.ok(linksTo(i.body, 203) && shows(i.body, "Strength Circuit"), "intermediate view lacks Spin Intervals or Strength Circuit");
  assert.ok(!shows(i.body, "Mat Pilates"), "intermediate view shows Mat Pilates");
}));
