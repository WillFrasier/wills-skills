import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { handle } from "../src/server.ts";
import { createSession, SESSION_COOKIE } from "../src/session.ts";
import { findUser } from "../src/db.ts";

export async function startServer(): Promise<{ url: string; server: Server }> {
  const server = createServer((req, res) => void handle(req, res));
  await new Promise<void>((resolve) => server.listen(0, resolve));
  const { port } = server.address() as AddressInfo;
  return { url: `http://localhost:${port}`, server };
}

export function cookieFor(userId: number): string {
  return `${SESSION_COOKIE}=${createSession(findUser(userId)!)}`;
}
