import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { handle } from "../src/server.ts";
import { setNow } from "../src/clock.ts";
import { resetStore } from "../src/store.ts";

/** The demo's default "now": Monday 9 March 2026, 07:30 UTC. */
export const DEMO_NOW = "2026-03-09T07:30:00Z";

export async function startServer(): Promise<{ url: string; server: Server }> {
  const server = createServer((req, res) => void handle(req, res));
  await new Promise<void>((resolve) => server.listen(0, resolve));
  const { port } = server.address() as AddressInfo;
  return { url: `http://localhost:${port}`, server };
}

/** Fresh seed data and a pinned clock. Call from beforeEach. */
export function freshStudio(at = DEMO_NOW): void {
  resetStore();
  setNow(at);
}

/** Signs in as a demo user and returns the Cookie header to send. */
export async function signInAs(url: string, userId: number): Promise<string> {
  const res = await fetch(`${url}/login?as=${userId}`, { redirect: "manual" });
  const cookie = res.headers.get("set-cookie");
  if (!cookie) throw new Error(`sign-in as ${userId} failed with ${res.status}`);
  return cookie.split(";")[0];
}

export async function get(url: string, path: string, cookie?: string): Promise<Response> {
  return fetch(url + path, { redirect: "manual", headers: cookie ? { cookie } : {} });
}

export async function post(url: string, path: string, cookie: string, form: Record<string, string | string[]> = {}): Promise<Response> {
  const body = new URLSearchParams();
  for (const [k, v] of Object.entries(form)) for (const one of [v].flat()) body.append(k, one);
  return fetch(url + path, {
    method: "POST",
    redirect: "manual",
    headers: { cookie, "content-type": "application/x-www-form-urlencoded" },
    body,
  });
}
