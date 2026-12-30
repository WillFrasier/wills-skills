// Helpers shared by the hidden checks of the manual Studio tasks (m01-m04). Design-neutral: they read what a
// person would see (page text, the flash after a redirect) or the in-memory tables through serve.ts.
import { spawn } from "node:child_process";
import { page, text, type Page } from "./_harness.ts";

// Starts the app with no STUDIO_NOW at all, as `npm start` would, and returns the visible text of the home page.
export async function homeWithDefaultClock(): Promise<string> {
  const entry = new URL("./serve.ts", import.meta.url).pathname;
  const env = { ...process.env, PORT: "0" } as Record<string, string | undefined>;
  delete env.STUDIO_NOW;
  const c = spawn("node", [entry], { env: env as NodeJS.ProcessEnv, stdio: ["ignore", "pipe", "ignore"] });
  try {
    const port = await new Promise<number>((resolve, reject) => {
      let buf = "";
      const timer = setTimeout(() => reject(new Error("server did not start")), 15000);
      c.stdout!.on("data", (d) => {
        buf += d;
        const m = buf.match(/^PORT (\d+)$/m);
        if (m) { clearTimeout(timer); resolve(Number(m[1])); }
      });
      c.once("exit", () => { clearTimeout(timer); reject(new Error("server exited at startup")); });
    });
    c.stdout!.resume();
    return text((await page(`http://localhost:${port}`, "/")).body);
  } finally {
    await new Promise<void>((resolve) => { c.once("exit", () => resolve()); c.kill(); setTimeout(resolve, 2000); });
  }
}

function notices(html: string): string {
  const parts = [
    ...html.matchAll(/<(p|div|section|span)\b[^>]*class="[^"]*\b(flash|notice|error|alert|success|message)\b[^"]*"[^>]*>[\s\S]*?<\/\1>/gi),
    ...html.matchAll(/<(p|div|section|span)\b[^>]*role="(status|alert)"[^>]*>[\s\S]*?<\/\1>/gi),
  ].map((m) => m[0]);
  return parts.join(" ");
}

// What a form submission told the user: the query of the redirect plus the notices on the page it lands on, or the
// notices on a page rendered in reply (the whole page when it has none).
export async function outcome(url: string, r: Page, cookie?: string): Promise<string> {
  if (r.status >= 300 && r.status < 400 && r.location) {
    const u = new URL(r.location, url);
    const qs = [...u.searchParams.values()].join(" ");
    const p = await page(url, u.pathname + u.search, cookie);
    return text(qs + " " + notices(p.body));
  }
  const n = notices(r.body);
  return text(n || r.body);
}

export const booked = (db: any, sessionId: number, userId: number) =>
  db.bookings.filter((b: any) => b.sessionId === sessionId && b.userId === userId && b.status === "booked");

// Every id-like value a form carries (path segments of its action, hidden fields), for retargeting it at another record.
export function retargetAll(action: string, fields: { name: string; type: string; value: string }[], from: number, to: number) {
  const act = action.replace(new RegExp(`(/|=)${from}(?=/|$|\\?|#|&)`, "g"), `$1${to}`);
  const set: Record<string, string> = {};
  for (const f of fields) if (f.type === "hidden" && f.value === String(from)) set[f.name] = String(to);
  return { action: act, set };
}
