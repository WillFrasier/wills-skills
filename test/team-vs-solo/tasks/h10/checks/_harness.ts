// Test harness for the hidden spec checks on the Studio app. Built to survive any reasonable implementation:
// - every check gets a fresh app process (serve.ts imports src/server.ts's exported `handle` and listens on port 0),
//   so state written by one check never reaches another, whatever module the agent keeps it in;
// - the clock is pinned with STUDIO_NOW (default: the demo's Mon 9 Mar 2026, 07:30 UTC) and moved with /__test_now;
// - sign-in goes through the demo route /login?as=N, falling back to serve.ts's in-process /__test_login;
// - forms are found by reading page HTML the way a browser would, so routes and field names are the agent's choice.
import { spawn, type ChildProcess } from "node:child_process";

export const DEMO_NOW = "2026-03-09T07:30:00Z";
let child: ChildProcess | null = null;

export async function startServer(now = DEMO_NOW): Promise<string> {
  const entry = new URL("./serve.ts", import.meta.url).pathname;
  const c = spawn("node", [entry], { env: { ...process.env, PORT: "0", STUDIO_NOW: now }, stdio: ["ignore", "pipe", "ignore"] });
  child = c;
  const port = await new Promise<number>((resolve, reject) => {
    let buf = "";
    const timer = setTimeout(() => reject(new Error("server did not start")), 15000);
    c.stdout!.on("data", (d) => {
      buf += d;
      const m = buf.match(/^PORT (\d+)$/m);
      if (m) { clearTimeout(timer); resolve(Number(m[1])); }
    });
    c.once("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(code === 3 ? "HARNESS: src/server.ts no longer exports handle()" : "server exited at startup"));
    });
  });
  c.stdout!.resume();
  return `http://localhost:${port}`;
}

export async function stopServer(): Promise<void> {
  if (!child) return;
  const c = child;
  child = null;
  await new Promise<void>((resolve) => { c.once("exit", () => resolve()); c.kill(); setTimeout(resolve, 2000); });
}

export async function withServer(fn: (url: string) => Promise<void>, now = DEMO_NOW): Promise<void> {
  const url = await startServer(now);
  try { await fn(url); } finally { await stopServer(); }
}

export async function login(url: string, as: number): Promise<string> {
  for (const path of [`/login?as=${as}`, `/__test_login?as=${as}`]) {
    const res = await fetch(url + path, { redirect: "manual" });
    await res.text();
    const raw = res.headers.getSetCookie().map((c) => c.split(";")[0]).filter((c) => !/=$/.test(c));
    if (raw.length > 0) return raw.join("; ");
  }
  throw new Error("HARNESS: could not sign in");
}

export async function setClock(url: string, iso: string): Promise<void> {
  await (await fetch(`${url}/__test_now?iso=${encodeURIComponent(iso)}`)).text();
}

export async function state(url: string): Promise<any> {
  return (await fetch(url + "/__test_state")).json();
}

export async function balance(url: string, user: number, day?: string): Promise<number> {
  const r = await fetch(`${url}/__test_balance?user=${user}${day ? `&day=${day}` : ""}`);
  return (await r.json()).balance;
}

export type Page = { status: number; body: string; location: string };

export async function page(url: string, path: string, cookie?: string): Promise<Page> {
  const res = await fetch(new URL(path, url), { redirect: "manual", headers: cookie ? { cookie } : {} });
  return { status: res.status, body: await res.text(), location: res.headers.get("location") ?? "" };
}

export async function post(url: string, path: string, cookie: string | undefined, form: Record<string, string> | URLSearchParams = {}): Promise<Page> {
  const body = form instanceof URLSearchParams ? form : new URLSearchParams(form);
  const res = await fetch(new URL(path.replace(/&amp;/g, "&"), url), {
    method: "POST", redirect: "manual",
    headers: { "content-type": "application/x-www-form-urlencoded", ...(cookie ? { cookie } : {}) },
    body: body.toString(),
  });
  return { status: res.status, body: await res.text(), location: res.headers.get("location") ?? "" };
}

// Visible text only: tags stripped, so attribute values (like an href) don't count as "shown".
export function text(html: string): string {
  return html.replace(/<script[\s\S]*?<\/script>/gi, " ").replace(/<style[\s\S]*?<\/style>/gi, " ").replace(/<[^>]+>/g, " ")
    .replace(/&amp;/g, "&").replace(/&#39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">")
    .replace(/&middot;/g, "·").replace(/&nbsp;/g, " ").replace(/\s+/g, " ");
}

// The page's own content: <main> if there is one, without the one-line flash notice.
export function main(html: string): string {
  const m = html.match(/<main[\s\S]*?<\/main>/i);
  return (m ? m[0] : html).replace(/<p class="flash"[\s\S]*?<\/p>/i, "");
}

// ---- links and forms ----

export function attr(s: string, n: string): string | null {
  const m = s.match(new RegExp(`(?:^|\\s)${n}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i"));
  return m ? (m[1] ?? m[2] ?? m[3] ?? "").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#39;/g, "'") : null;
}

export type Link = { href: string; text: string };

export function links(html: string): Link[] {
  return [...html.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/gi)].map((m) => ({ href: attr(m[1], "href") ?? "", text: text(m[2]).trim() }));
}

export type Option = { value: string; label: string; selected: boolean };
export type Field = { tag: string; name: string; type: string; value: string; checked: boolean; options: Option[] };
// `context` is the form plus the table row or list item around it, so a per-row form can be told apart by its row.
export type Form = { action: string; method: string; fields: Field[]; inner: string; context: string; button: string };

export function forms(html: string): Form[] {
  const out: Form[] = [];
  for (const m of html.matchAll(/<form\b([^>]*)>([\s\S]*?)<\/form>/gi)) {
    const fields: Field[] = [];
    for (const f of m[2].matchAll(/<input\b([^>]*)>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "input", name, type: (attr(f[1], "type") ?? "text").toLowerCase(), value: attr(f[1], "value") ?? "", checked: /\schecked\b/i.test(f[1]), options: [] });
    }
    for (const f of m[2].matchAll(/<textarea\b([^>]*)>([\s\S]*?)<\/textarea>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "textarea", name, type: "textarea", value: text(f[2]).trim() === "" ? "" : f[2].replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'"), checked: false, options: [] });
    }
    for (const f of m[2].matchAll(/<select\b([^>]*)>([\s\S]*?)<\/select>/gi)) {
      const name = attr(f[1], "name");
      const options = [...f[2].matchAll(/<option\b([^>]*)>([\s\S]*?)(?=<option\b|<\/option>|$)/gi)].map((o) => ({
        value: attr(o[1], "value") ?? text(o[2]).trim(), label: text(o[2]).trim(), selected: /\sselected\b/i.test(o[1]),
      }));
      const sel = options.find((o) => o.selected) ?? options[0];
      if (name) fields.push({ tag: "select", name, type: "select", value: sel?.value ?? "", checked: false, options });
    }
    const start = m.index ?? 0;
    const before = html.slice(Math.max(0, start - 1500), start);
    const rowStart = Math.max(before.lastIndexOf("<tr"), before.lastIndexOf("<li"));
    const context = (rowStart >= 0 ? before.slice(rowStart) : "") + m[0];
    const buttons = [...m[2].matchAll(/<button\b[^>]*>([\s\S]*?)<\/button>/gi)].map((b) => text(b[1]).trim());
    const submits = fields.filter((f) => f.type === "submit").map((f) => f.value);
    const action = attr(m[1], "action") ?? "";
    const method = (attr(m[1], "method") ?? "get").toLowerCase();
    out.push({ action, method, fields, inner: m[2], context, button: [...buttons, ...submits].join(" ") });
    // A button with its own formaction or its own name=value (say, one per table row inside a bigger form) acts as a form
    // of its own, carrying the row's context.
    for (const b of m[2].matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/gi)) {
      const fa = attr(b[1], "formaction") ?? (attr(b[1], "name") ? action : null);
      if (fa === null) continue;
      const at = start + m[0].indexOf(m[2]) + (b.index ?? 0);
      const pre = html.slice(Math.max(0, at - 1500), at);
      const rs = Math.max(pre.lastIndexOf("<tr"), pre.lastIndexOf("<li"));
      const extra = attr(b[1], "name") ? [{ tag: "button", name: attr(b[1], "name")!, type: "hidden", value: attr(b[1], "value") ?? "", checked: false, options: [] }] : [];
      out.push({ action: fa, method: (attr(b[1], "formmethod") ?? method).toLowerCase(), fields: [...fields.filter((f) => f.type !== "checkbox"), ...extra],
        inner: b[0], context: (rs >= 0 ? pre.slice(rs) : "") + b[0], button: text(b[2]).trim() });
    }
  }
  return out;
}

export function postForms(html: string): Form[] {
  return forms(html).filter((f) => f.method === "post" && !/\/logout\b/.test(f.action));
}

// A form's values as a browser would send them, with `set` overriding (a value of null drops the field).
export function values(form: Form, set: Record<string, string | null> = {}): URLSearchParams {
  const p = new URLSearchParams();
  for (const f of form.fields) {
    if (f.name in set) continue;
    if (f.type === "submit" || f.type === "button" || f.type === "image") continue;
    if ((f.type === "checkbox" || f.type === "radio") && !f.checked) continue;
    if (f.type === "radio" && p.has(f.name)) continue;
    p.append(f.name, f.value);
  }
  for (const [k, v] of Object.entries(set)) if (v !== null) p.set(k, v);
  return p;
}

// Submits a form found on `pagePath`. If the reply is a confirmation page (a POST form carrying one of the values
// just sent as a hidden field), confirms it once.
export async function submit(url: string, pagePath: string, cookie: string | undefined, form: Form, set: Record<string, string | null> = {}, action?: string): Promise<Page> {
  const target = new URL((action ?? form.action) || pagePath, new URL(pagePath, url)).toString();
  const sent = values(form, set);
  const r = await post(url, target, cookie, sent);
  if (r.status === 200) {
    const mine = new Set(Object.values(set).filter((v): v is string => typeof v === "string" && v !== ""));
    const confirm = postForms(r.body).find((f) => f.fields.some((x) => x.type === "hidden" && mine.has(x.value)));
    if (confirm) return post(url, new URL(confirm.action || target, target).toString(), cookie, values(confirm));
  }
  return r;
}

// Finds a form: on each start page first, then on pages those pages link to (one level) when `follow` accepts the link.
export async function discover(url: string, cookie: string | undefined, starts: string[], pick: (f: Form, path: string) => boolean,
  follow: (l: Link) => boolean = () => false): Promise<{ path: string; form: Form } | null> {
  const seen = new Set<string>();
  const queue: string[] = [];
  for (const s of starts) {
    if (seen.has(s)) continue;
    seen.add(s);
    const p = await page(url, s, cookie);
    if (p.status !== 200) continue;
    const f = postForms(p.body).find((x) => pick(x, s));
    if (f) return { path: s, form: f };
    for (const l of links(p.body)) {
      if (!follow(l)) continue;
      const u = new URL(l.href, url + s);
      if (u.origin !== new URL(url).origin) continue;
      const path = u.pathname + u.search;
      if (!seen.has(path)) { seen.add(path); queue.push(path); }
    }
  }
  for (const s of queue.slice(0, 12)) {
    const p = await page(url, s, cookie);
    if (p.status !== 200) continue;
    const f = postForms(p.body).find((x) => pick(x, s));
    if (f) return { path: s, form: f };
  }
  return null;
}

// The path part of a form action, for retargeting a form from one record to another (e.g. /x/6/y -> /x/1/y).
export function retarget(action: string, from: string, to: string): string {
  return action.replace(new RegExp(`(/)${from}(?=/|$|\\?|#)`), `$1${to}`);
}
