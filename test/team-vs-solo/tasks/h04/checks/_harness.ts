// Test harness for the hidden checks. Built to survive any reasonable implementation:
// - every check gets a fresh server process (serve.ts on an OS-assigned port), so state never leaks between checks;
// - sign-in goes through the demo route /login?as=N, or serve.ts's in-process /__test_login if that route was closed;
// - forms and links are found by reading the HTML the way a browser would, so routes and field names are the app's choice.
import { spawn, type ChildProcess } from "node:child_process";

let child: ChildProcess | null = null;

export async function startServer(entry = new URL("./serve.ts", import.meta.url).pathname, cwd?: string): Promise<string> {
  // PORT 0: the OS picks a free port and serve.ts prints it.
  const c = spawn("node", [entry], { cwd, env: { ...process.env, PORT: "0" }, stdio: ["ignore", "pipe", "ignore"] });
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

export async function withServer(fn: (url: string) => Promise<void>): Promise<void> {
  const url = await startServer();
  try { await fn(url); } finally { await stopServer(); }
}

// Signs in, or returns null if neither route gives a session cookie.
export async function trySignIn(url: string, as: number): Promise<string | null> {
  for (const path of [`/login?as=${as}`, `/__test_login?as=${as}`]) {
    const res = await fetch(url + path, { redirect: "manual" });
    await res.text();
    const raw = res.headers.getSetCookie().map((c) => c.split(";")[0]).filter((c) => !/=$/.test(c));
    if (raw.length > 0) return raw.join("; ");
  }
  return null;
}

export async function login(url: string, as: number): Promise<string> {
  const c = await trySignIn(url, as);
  if (!c) throw new Error("HARNESS: could not sign in");
  return c;
}

export type Page = { status: number; body: string; location: string; type: string; cookies: string[] };

export async function page(url: string, path: string, cookie?: string | null): Promise<Page> {
  const res = await fetch(new URL(path, url), { redirect: "manual", headers: cookie ? { cookie } : {} });
  return { status: res.status, body: await res.text(), location: res.headers.get("location") ?? "",
    type: res.headers.get("content-type") ?? "", cookies: res.headers.getSetCookie() };
}

// Visible text only: tags stripped, so attribute values don't count as "shown".
export function text(html: string): string {
  return html.replace(/<script[\s\S]*?<\/script>/gi, " ").replace(/<style[\s\S]*?<\/style>/gi, " ").replace(/<[^>]+>/g, " ")
    .replace(/&amp;/g, "&").replace(/&#39;|&apos;|&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&nbsp;/g, " ")
    .replace(/&middot;/g, "·").replace(/\s+/g, " ");
}

export function main(html: string): string {
  const m = html.match(/<main[\s\S]*?<\/main>/i);
  return m ? m[0] : html;
}

export function hrefs(html: string): string[] {
  return [...html.matchAll(/<a\b[^>]*\bhref\s*=\s*(?:"([^"]*)"|'([^']*)')/gi)].map((m) => (m[1] ?? m[2]).replace(/&amp;/g, "&"));
}

// ---- forms ----

export type Field = { tag: string; name: string; type: string; value: string; checked: boolean; placeholder: string; options: { value: string; label: string }[] };
export type Form = { action: string; method: string; fields: Field[]; inner: string; page: string };

function attr(s: string, n: string): string | null {
  const m = s.match(new RegExp(`(?:^|\\s)${n}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i"));
  return m ? (m[1] ?? m[2] ?? m[3] ?? "") : null;
}
const has = (s: string, n: string) => new RegExp(`(?:^|\\s)${n}(?:\\s|=|$)`, "i").test(s);

export function forms(html: string, pagePath = "/"): Form[] {
  const out: Form[] = [];
  for (const m of html.matchAll(/<form\b([^>]*)>([\s\S]*?)<\/form>/gi)) {
    const fields: Field[] = [];
    for (const f of m[2].matchAll(/<input\b([^>]*?)\/?>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "input", name, type: (attr(f[1], "type") ?? "text").toLowerCase(), value: attr(f[1], "value") ?? "",
        checked: has(f[1], "checked"), placeholder: attr(f[1], "placeholder") ?? "", options: [] });
    }
    for (const f of m[2].matchAll(/<textarea\b([^>]*)>([\s\S]*?)<\/textarea>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "textarea", name, type: "textarea", value: f[2], checked: false, placeholder: attr(f[1], "placeholder") ?? "", options: [] });
    }
    for (const f of m[2].matchAll(/<select\b([^>]*)>([\s\S]*?)<\/select>/gi)) {
      const name = attr(f[1], "name");
      const options = [...f[2].matchAll(/<option\b([^>]*)>([\s\S]*?)<\/option>/gi)]
        .map((o) => ({ value: attr(o[1], "value") ?? text(o[2]).trim(), label: text(o[2]).trim() }));
      if (name) fields.push({ tag: "select", name, type: "select", value: options[0]?.value ?? "", checked: false, placeholder: "", options });
    }
    // A named submit button counts as a field (some forms branch on it).
    for (const f of m[2].matchAll(/<button\b([^>]*)>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "button", name, type: "button", value: attr(f[1], "value") ?? "", checked: false, placeholder: "", options: [] });
    }
    out.push({ action: (attr(m[1], "action") ?? "").replace(/&amp;/g, "&"), method: (attr(m[1], "method") ?? "get").toLowerCase(), fields, inner: m[2], page: pagePath });
  }
  return out;
}

// Everything a person reads or a server routes on: action, visible text, button labels, field names and values.
export function describe(f: Form): string {
  const buttons = [...f.inner.matchAll(/<(?:button|input)\b([^>]*)>([^<]*)/gi)].map((b) => `${attr(b[1], "value") ?? ""} ${b[2]}`).join(" ");
  return `${f.action} ${text(f.inner)} ${buttons} ${f.fields.map((x) => `${x.name}=${x.value}`).join(" ")}`;
}

export const isPost = (f: Form) => f.method === "post" && !/^\/?(cart|checkout)(\/|$|\?)/.test(f.action.replace(/^https?:\/\/[^/]+/, ""));

export type Sent = { status: number; location: string; body: string; cookies: string[] };

// Submits a form as a browser would: hidden and preset values, checked boxes, first option of selects; `set` overrides.
export async function submit(url: string, form: Form, cookie: string | null | undefined, set: Record<string, string | string[] | null> = {},
  action?: string): Promise<Sent> {
  const params = new URLSearchParams();
  const done = new Set<string>();
  for (const [k, v] of Object.entries(set)) {
    done.add(k);
    if (v === null) continue;
    for (const x of Array.isArray(v) ? v : [v]) params.append(k, x);
  }
  let buttonUsed = false;
  for (const x of form.fields) {
    if (done.has(x.name)) continue;
    if (x.type === "checkbox" || x.type === "radio") { if (x.checked) params.append(x.name, x.value || "on"); continue; }
    if (x.tag === "button" || x.type === "submit") { if (!buttonUsed) { params.append(x.name, x.value); buttonUsed = true; } continue; }
    if (params.has(x.name)) continue;
    params.set(x.name, x.value);
  }
  const target = new URL(action ?? (form.action || form.page), url + form.page);
  const res = await fetch(target, {
    method: "POST", redirect: "manual",
    headers: { "content-type": "application/x-www-form-urlencoded", ...(cookie ? { cookie } : {}) },
    body: params.toString(),
  });
  return { status: res.status, location: res.headers.get("location") ?? "", body: await res.text(), cookies: res.headers.getSetCookie() };
}

// Same-site page paths linked from `html`, minus assets and routes that act on GET.
export function pageLinks(html: string): string[] {
  const out = new Set<string>();
  for (const h of hrefs(html)) {
    let p: string;
    try { const u = new URL(h, "http://x"); if (u.host !== "x") continue; p = u.pathname + u.search; } catch { continue; }
    if (/^\/(covers|style\.css|login|logout|signout|sign-out)/i.test(p) || /\.(svg|png|jpe?g|css|js|ico)$/i.test(p)) continue;
    out.add(p);
  }
  return [...out];
}

// Pages to look through for a feature: the given starting pages, everything they link to, and a few likely paths.
export async function crawl(url: string, cookie: string | null | undefined, start: string[], guesses: string[]): Promise<{ path: string; body: string; type: string }[]> {
  const seen = new Set<string>(), out: { path: string; body: string; type: string }[] = [];
  const queue = [...start];
  const visit = async (p: string, follow: boolean) => {
    if (seen.has(p) || seen.size > 60) return;
    seen.add(p);
    const r = await page(url, p, cookie);
    if (r.status !== 200) return;
    out.push({ path: p, body: r.body, type: r.type });
    if (follow) for (const l of pageLinks(r.body)) if (!/^\/book\//.test(l)) await visit(l, false);
  };
  for (const p of queue) await visit(p, true);
  for (const p of guesses) await visit(p, false);
  return out;
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
