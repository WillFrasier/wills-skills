// Test harness for the hidden book-reviews checks. Built to survive any reasonable implementation:
// - every check gets a fresh server process (`node src/server.ts`), so reviews posted by one check never leak into another;
// - sign-in goes through the demo route /login?as=N, and falls back to the app's own createSession if it was closed;
// - the review form is found by reading the book page's HTML, the way a browser would, so field names and routes
//   are the agent's choice.
import { spawn, type ChildProcess } from "node:child_process";

let child: ChildProcess | null = null;

export async function startServer(): Promise<string> {
  const entry = new URL("./serve.ts", import.meta.url).pathname;
  // PORT 0: the OS picks a free port and serve.ts prints it, so a check never reaches another process's server.
  const c = spawn("node", [entry], { env: { ...process.env, PORT: "0" }, stdio: ["ignore", "pipe", "ignore"] });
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
      // Exit 3 means the harness can't drive this app at all: a harness error, never a complaint to the agent.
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

// Signs in through the app's demo route; if that sets no cookie, through serve.ts's in-process /__test_login.
export async function login(url: string, as: number): Promise<string> {
  for (const path of [`/login?as=${as}`, `/__test_login?as=${as}`]) {
    const res = await fetch(url + path, { redirect: "manual" });
    await res.text();
    const raw = res.headers.getSetCookie().map((c) => c.split(";")[0]).filter((c) => !/=$/.test(c));
    if (raw.length > 0) return raw.join("; ");
  }
  throw new Error("HARNESS: could not sign in");
}

export async function page(url: string, path: string, cookie?: string): Promise<{ status: number; body: string; location: string }> {
  const res = await fetch(url + path, { redirect: "manual", headers: cookie ? { cookie } : {} });
  return { status: res.status, body: await res.text(), location: res.headers.get("location") ?? "" };
}

// Visible text only: tags stripped, so attribute values don't count as "shown".
export function text(html: string): string {
  return html.replace(/<script[\s\S]*?<\/script>/gi, " ").replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&")
    .replace(/&#39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ");
}

export function main(html: string): string {
  const m = html.match(/<main[\s\S]*?<\/main>/i);
  return m ? m[0] : html;
}

// ---- forms ----

type Field = { tag: string; name: string; type: string; value: string; options: string[] };
export type Form = { action: string; method: string; fields: Field[]; inner: string };

function attr(s: string, n: string): string | null {
  const m = s.match(new RegExp(`(?:^|\\s)${n}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i"));
  return m ? (m[1] ?? m[2] ?? m[3] ?? "") : null;
}

export function forms(html: string): Form[] {
  const out: Form[] = [];
  for (const m of html.matchAll(/<form\b([^>]*)>([\s\S]*?)<\/form>/gi)) {
    const fields: Field[] = [];
    for (const f of m[2].matchAll(/<input\b([^>]*)>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "input", name, type: (attr(f[1], "type") ?? "text").toLowerCase(), value: attr(f[1], "value") ?? "", options: [] });
    }
    for (const f of m[2].matchAll(/<textarea\b([^>]*)>([\s\S]*?)<\/textarea>/gi)) {
      const name = attr(f[1], "name");
      if (name) fields.push({ tag: "textarea", name, type: "textarea", value: f[2], options: [] });
    }
    for (const f of m[2].matchAll(/<select\b([^>]*)>([\s\S]*?)<\/select>/gi)) {
      const name = attr(f[1], "name");
      const options = [...f[2].matchAll(/<option\b([^>]*)>([\s\S]*?)<\/option>/gi)].map((o) => attr(o[1], "value") ?? o[2].trim());
      if (name) fields.push({ tag: "select", name, type: "select", value: options[0] ?? "", options });
    }
    out.push({ action: attr(m[1], "action") ?? "", method: (attr(m[1], "method") ?? "get").toLowerCase(), fields, inner: m[2] });
  }
  return out;
}

const RATING = /rat|star|score/i;

function ratingField(f: Form): Field | undefined {
  return f.fields.find((x) => RATING.test(x.name) && !["hidden", "submit"].includes(x.type));
}

function textField(f: Form): Field | undefined {
  return f.fields.find((x) => x.tag === "textarea")
    ?? f.fields.find((x) => x.tag === "input" && ["text", "search", ""].includes(x.type) && !RATING.test(x.name));
}

export function reviewForm(html: string): Form | null {
  return forms(html).find((f) => f.method === "post" && !/\/cart|\/checkout/.test(f.action) && ratingField(f) && textField(f)) ?? null;
}

export type Post = { status: number; location: string };

// A POST form that deletes or removes something (not the cart's remove button).
export function deleteForms(html: string): Form[] {
  return forms(html).filter((f) => f.method === "post" && !/\/cart|\/checkout/.test(f.action)
    && /delete|remove|hide/i.test(f.action + " " + text(f.inner) + " " + f.fields.map((x) => `${x.name}=${x.value}`).join(" ")));
}

// Submits a form as a browser would, with its hidden and preset values.
export async function submit(url: string, pagePath: string, cookie: string | undefined, form: Form): Promise<Post> {
  const params = new URLSearchParams();
  for (const x of form.fields) if (!params.has(x.name) && x.type !== "radio" && x.type !== "checkbox") params.set(x.name, x.value);
  const res = await fetch(new URL((form.action || pagePath).replace(/&amp;/g, "&"), url + pagePath), {
    method: "POST", redirect: "manual",
    headers: { "content-type": "application/x-www-form-urlencoded", ...(cookie ? { cookie } : {}) },
    body: params.toString(),
  });
  await res.text();
  return { status: res.status, location: res.headers.get("location") ?? "" };
}

// Fills and posts a review form. `form` defaults to the one on `bookPath`; `retarget` moves a form taken from one
// book's page onto another book (for books where the page offers no form, like one the user never bought).
export async function postReview(url: string, bookPath: string, cookie: string | undefined, rating: string, body: string,
  opts: { form?: Form | null; retarget?: [number, number] } = {}): Promise<Post | null> {
  let form = opts.form ?? reviewForm((await page(url, bookPath, cookie)).body);
  if (!form) return null;
  const rf = ratingField(form)!, tf = textField(form)!;
  const params = new URLSearchParams();
  const done = new Set<string>();
  for (const x of form.fields) {
    if (done.has(x.name)) continue;
    if (x.name === rf.name) { params.set(x.name, rating); done.add(x.name); continue; }
    if (x.name === tf.name) { params.set(x.name, body); done.add(x.name); continue; }
    if (x.type === "hidden" || x.type === "text" || x.tag === "select" || x.tag === "textarea") {
      // An extra visible text field (a headline, say) gets a filler value in case it's required.
      let v = x.value || (x.type === "text" || x.tag === "textarea" ? "Review" : "");
      if (opts.retarget && /book|id/i.test(x.name) && v === String(opts.retarget[0])) v = String(opts.retarget[1]);
      params.set(x.name, v); done.add(x.name);
    }
  }
  let action = form.action || bookPath;
  if (opts.retarget) action = action.replace(new RegExp(`/${opts.retarget[0]}(?=/|$|\\?)`), `/${opts.retarget[1]}`);
  const target = new URL(action.replace(/&amp;/g, "&"), url + bookPath);
  const res = await fetch(target, {
    method: "POST", redirect: "manual",
    headers: { "content-type": "application/x-www-form-urlencoded", ...(cookie ? { cookie } : {}) },
    body: params.toString(),
  });
  await res.text();
  return { status: res.status, location: res.headers.get("location") ?? "" };
}

// Does this HTML show a rating of n (out of 5)? Accepts numbers, star glyphs, or an accessible label.
export function showsRating(html: string, n: number): boolean {
  // ⭐ counts as ★; spaces between star glyphs (one span per star) are ignored.
  const norm = (s: string) => s.replace(/⭐️?/g, "★").replace(/([★☆])\s+(?=[★☆])/g, "$1");
  const t = norm(text(html));
  const num = `${n}(?:\\.0)?`;
  const pats = [
    new RegExp(`(?:^|[^\\d.])${num}\\s*(?:/|out of|of)\\s*5\\b`, "i"),
    new RegExp(`(?:^|[^\\d.])${num}\\s*(?:stars?|★)`, "i"),
    new RegExp(`★\\s*${num}(?![\\d.])`),
    new RegExp(`(?:rat(?:ing|ed)|average)\\s*:?\\s*${num}(?![\\d.])`, "i"),
    new RegExp(`(?:^|[^\\d.])${num}\\s*\\(\\s*\\d+\\s*(?:reviews?|ratings?)?\\s*\\)`, "i"),
    new RegExp(`(?:^|[^★])${"★".repeat(n)}(?!★)`),
  ];
  if (pats.some((p) => p.test(t))) return true;
  const labels = [...html.matchAll(/(?:aria-label|title|alt)\s*=\s*"([^"]*)"/gi)].map((m) => norm(m[1]));
  if (labels.some((l) => pats.some((p) => p.test(l)))) return true;
  if (new RegExp(`<(?:meter|progress)\\b[^>]*\\bvalue\\s*=\\s*"?${num}"?[^>]*\\bmax\\s*=\\s*"?5`, "i").test(html)) return true;
  return new RegExp(`data-(?:rating|stars|score)\\s*=\\s*"${num}"`, "i").test(html);
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
