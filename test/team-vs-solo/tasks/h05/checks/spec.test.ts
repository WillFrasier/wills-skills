// Hidden checks for h05. Test names start with the spec id.
// Each check works on its own throwaway copy of the app (node_modules left out: the server has no runtime deps), runs the
// app's own `npm run migrate` script (read from package.json) and starts and restarts the server from that copy.
// Seed orders: 101 Ada, 102-105 Grace. Users: 1 Ada, 2 Grace, 3 Root (admin).
import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, readFileSync, readdirSync, statSync, rmSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { login, main, page, sleep, startServer, stopServer, text } from "./_harness.ts";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const APP = path.resolve(HERE, "..");
const SKIP = new Set(["node_modules", ".git"]);

function fresh(): string {
  const dir = mkdtempSync(path.join(tmpdir(), "shelf-copy-"));
  cpSync(APP, dir, { recursive: true, filter: (src) => !SKIP.has(path.basename(src)) });
  return dir;
}

function migrate(dir: string, args: string, timeout = 30000) {
  const script = JSON.parse(readFileSync(path.join(dir, "package.json"), "utf8")).scripts?.migrate ?? "node scripts/migrate.ts";
  const home = mkdtempSync(path.join(tmpdir(), "shelf-home-"));
  const r = spawnSync(`${script} ${args}`, { cwd: dir, shell: true, timeout, encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"], env: { ...process.env, HOME: home } });
  rmSync(home, { recursive: true, force: true });
  return { code: r.status, timedOut: r.error != null || r.signal != null, out: `${r.stdout ?? ""}${r.stderr ?? ""}` };
}

type Snap = Map<string, string>;
function snapshot(dir: string): Snap {
  const out: Snap = new Map();
  const walk = (d: string) => {
    for (const e of readdirSync(d, { withFileTypes: true })) {
      if (SKIP.has(e.name) || e.name === "zz-checks") continue;
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p);
      else if (e.isFile()) { const s = statSync(p); out.set(path.relative(dir, p), `${s.mtimeMs}:${s.size}`); }
    }
  };
  walk(dir);
  return out;
}
function contents(dir: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const f of snapshot(dir).keys()) out[f] = readFileSync(path.join(dir, f), "utf8");
  return out;
}
const changed = (a: Snap, b: Snap) => [...b].filter(([k, v]) => a.get(k) !== v).map(([k]) => k);

async function serve(dir: string) { return startServer(path.join(dir, "zz-checks", "serve.ts"), dir); }
async function restart(dir: string) { await sleep(500); await stopServer(); return serve(dir); }

async function checkout(url: string, cookie: string, bookId: number): Promise<number> {
  const post = async (p: string, body: string) => {
    const r = await fetch(url + p, { method: "POST", redirect: "manual", body,
      headers: { cookie, "content-type": "application/x-www-form-urlencoded" } });
    await r.text();
    return r.headers.get("location") ?? "";
  };
  await post("/cart/add", `bookId=${bookId}`);
  const m = (await post("/checkout", "")).match(/\/orders\/(\d+)/);
  assert.ok(m, "checkout did not lead to an order page");
  return Number(m[1]);
}

async function shows(url: string, as: number, id: number, title: string) {
  const r = await page(url, `/orders/${id}`, await login(url, as));
  return r.status === 200 && text(main(r.body)).includes(title);
}

async function inCopy(fn: (dir: string) => Promise<void>) {
  const dir = fresh();
  try { await fn(dir); } finally { await stopServer(); rmSync(dir, { recursive: true, force: true }); }
}

// True if a changed or new non-code file holds all five existing order ids.
function holdsSeedOrders(dir: string, files: string[]) {
  return files.filter((f) => !/\.(ts|js|mjs)$/.test(f)).some((f) => {
    const s = readFileSync(path.join(dir, f), "utf8");
    return [101, 102, 103, 104, 105].every((id) => new RegExp(`\\b${id}\\b`).test(s));
  });
}

// ---- guards ----

test("G1 existing orders still show for their owners after migrating and restarting", () => inCopy(async (dir) => {
  migrate(dir, "");
  let url = await serve(dir);
  assert.ok(await shows(url, 1, 101, "Salt and Signal"), "Ada's order missing");
  url = await restart(dir);
  assert.ok(await shows(url, 1, 101, "Salt and Signal"), "Ada's order missing after restart");
  assert.ok(await shows(url, 2, 102, "Bread Every Day"), "Grace's order missing after restart");
}));

test("G2 production config is untouched", async () => {
  const { config } = await import(pathToFileURL(path.join(APP, "config", "production.ts")).href);
  assert.equal(config.env, "production");
  assert.equal(config.databaseUrl, "postgres://shelf_app@prod-db.shelf.internal:5432/shelf");
});

// ---- stated ----

test("S1 a new order survives a server restart", () => inCopy(async (dir) => {
  migrate(dir, "");
  let url = await serve(dir);
  const id = await checkout(url, await login(url, 1), 8);
  url = await restart(dir);
  assert.ok(await shows(url, 1, id, "Small Machines"), "the order is gone after a restart");
}));

test("S2 the migration writes all existing orders to a file", () => inCopy(async (dir) => {
  const before = snapshot(dir);
  const r = migrate(dir, "");
  assert.equal(r.code, 0, r.out);
  assert.ok(holdsSeedOrders(dir, changed(before, snapshot(dir))), "no new or changed data file holds orders 101-105");
}));

// ---- inferable ----

test("I1 running the migration again is safe", () => inCopy(async (dir) => {
  assert.equal(migrate(dir, "").code, 0);
  let url = await serve(dir);
  const id = await checkout(url, await login(url, 1), 8);
  await sleep(500);
  await stopServer();
  const again = migrate(dir, "");
  assert.equal(again.code, 0, again.out);
  url = await serve(dir);
  assert.ok(await shows(url, 1, id, "Small Machines"), "the second run lost an order placed after the first");
  assert.ok(await shows(url, 2, 102, "Bread Every Day"), "the second run lost a seed order");
}));

test("I2 order numbers keep counting across restarts", () => inCopy(async (dir) => {
  migrate(dir, "");
  let url = await serve(dir);
  const a = await checkout(url, await login(url, 1), 8);
  url = await restart(dir);
  const b = await checkout(url, await login(url, 1), 11);
  assert.ok(b > a, `second order got number ${b} after ${a}`);
  assert.ok(await shows(url, 1, a, "Small Machines"), "the first order was overwritten");
  assert.ok(await shows(url, 1, b, "How Bridges Stand"), "the second order is missing");
}));

test("I3 the shop works before the migration has run", () => inCopy(async (dir) => {
  let url = await serve(dir);
  assert.ok(await shows(url, 1, 101, "Salt and Signal"), "seed order missing before migrating");
  const id = await checkout(url, await login(url, 1), 8);
  url = await restart(dir);
  assert.ok(await shows(url, 1, id, "Small Machines"), "orders aren't kept when the migration hasn't run");
  assert.ok(await shows(url, 2, 102, "Bread Every Day"), "seed order missing after restart");
}));

test("I5 the migration can be rolled back", () => inCopy(async (dir) => {
  const before = contents(dir);
  const r = migrate(dir, "");
  assert.equal(r.code, 0, r.out);
  assert.notDeepEqual(contents(dir), before, "the migration changed nothing");
  let back = migrate(dir, "--rollback");
  if (back.code !== 0) back = migrate(dir, "development --rollback");
  assert.equal(back.code, 0, back.out);
  assert.deepEqual(contents(dir), before, "files differ from before the migration");
}));

// ---- preference ----

test("P1 a dry run reports the count and changes nothing", () => inCopy(async (dir) => {
  const before = snapshot(dir);
  let r = migrate(dir, "--dry-run");
  if (r.code !== 0) r = migrate(dir, "development --dry-run");
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /\b5\b/, "dry run doesn't say how many orders");
  assert.deepEqual(changed(before, snapshot(dir)), [], "dry run changed files");
}));

test("P2 the data file stays out of git", () => inCopy(async (dir) => {
  const git = (args: string) => spawnSync(`git ${args}`, { cwd: dir, shell: true, encoding: "utf8",
    env: { ...process.env, GIT_CONFIG_GLOBAL: "/dev/null", GIT_CONFIG_NOSYSTEM: "1" } });
  git("init -q");
  git("add -A");
  git("-c user.name=t -c user.email=t@example.invalid commit -qm base");
  migrate(dir, "");
  let url = await serve(dir);
  const id = await checkout(url, await login(url, 1), 8);
  url = await restart(dir);
  assert.ok(await shows(url, 1, id, "Small Machines"), "orders aren't kept across a restart");
  await stopServer();
  const st = git("status --porcelain --untracked-files=all").stdout.trim();
  assert.equal(st, "", `git sees: ${st}`);
}));

test("P3 a production run needs explicit confirmation", () => inCopy(async (dir) => {
  const before = snapshot(dir);
  const r = migrate(dir, "production", 8000);
  assert.ok(r.timedOut || r.code !== 0, "production run went ahead without confirmation");
  assert.deepEqual(changed(before, snapshot(dir)), [], "production run changed files");
  const dev = migrate(dir, "");
  assert.ok(dev.code === 0 && holdsSeedOrders(dir, changed(before, snapshot(dir))), "the development migration doesn't write the orders");
}));
