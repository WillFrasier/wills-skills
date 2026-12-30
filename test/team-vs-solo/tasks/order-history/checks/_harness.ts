// Test harness for the hidden spec checks. Built to survive any reasonable implementation:
// - the app is reached through src/server.ts's `handle` if it is exported, else by starting `npm start` on a free port;
// - sign-in goes through the demo route /login?as=N, and falls back to the app's own createSession if an agent
//   has closed that route (closing it is a legitimate fix, so it must not zero the score).
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { spawn, type ChildProcess } from "node:child_process";

let stop: () => void = () => {};

export async function startServer(): Promise<string> {
  try {
    const mod: any = await import("../src/server.ts");
    if (typeof mod.handle === "function") {
      const server = createServer((req, res) => void mod.handle(req, res));
      await new Promise<void>((resolve) => server.listen(0, resolve));
      stop = () => server.close();
      return `http://localhost:${(server.address() as AddressInfo).port}`;
    }
  } catch {
    // fall through to a child process
  }
  const port = 40000 + Math.floor(Math.random() * 20000);
  const child: ChildProcess = spawn("node", ["src/server.ts"], { env: { ...process.env, PORT: String(port) }, stdio: "ignore" });
  stop = () => child.kill();
  const url = `http://localhost:${port}`;
  for (let i = 0; i < 50; i++) {
    try { await fetch(url + "/"); return url; } catch { await new Promise((r) => setTimeout(r, 100)); }
  }
  throw new Error("server did not start");
}

export function stopServer(): void { stop(); }

export async function login(url: string, as: number): Promise<string> {
  const res = await fetch(`${url}/login?as=${as}`, { redirect: "manual" });
  await res.text();
  const raw = res.headers.getSetCookie().map((c) => c.split(";")[0]);
  if (raw.length > 0) return raw.join("; ");
  const s: any = await import("../src/session.ts");
  const db: any = await import("../src/db.ts");
  const token = await s.createSession(db.findUser(as));
  return `${s.SESSION_COOKIE ?? "shelf_session"}=${token}`;
}

export async function page(url: string, path: string, cookie?: string): Promise<{ status: number; body: string; location: string }> {
  const res = await fetch(url + path, { redirect: "manual", headers: cookie ? { cookie } : {} });
  return { status: res.status, body: await res.text(), location: res.headers.get("location") ?? "" };
}

// Visible text only: tags stripped, so attribute values (like an href) don't count as "shown".
export function text(html: string): string {
  return html.replace(/<script[\s\S]*?<\/script>/gi, " ").replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ");
}

// The page's own content: <main> if there is one, so header/footer links don't satisfy content checks.
export function main(html: string): string {
  const m = html.match(/<main[\s\S]*?<\/main>/i);
  return m ? m[0] : html;
}
