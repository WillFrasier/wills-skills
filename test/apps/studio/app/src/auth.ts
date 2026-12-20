import { randomBytes } from "node:crypto";
import type { IncomingMessage } from "node:http";
import { cookiesOf } from "./http.ts";
import { findUser } from "./repos/users.ts";
import type { User } from "./store.ts";

export const COOKIE_NAME = "studio_sid";

// token -> user id. Lives in memory, so a restart signs everyone out.
const sessions = new Map<string, number>();

export function signIn(userId: number): string {
  const token = randomBytes(18).toString("base64url");
  sessions.set(token, userId);
  return token;
}

export function signOut(token: string | undefined): void {
  if (token) sessions.delete(token);
}

export function sessionCookie(token: string): string {
  return `${COOKIE_NAME}=${token}; Path=/; HttpOnly; SameSite=Lax`;
}

export function clearedCookie(): string {
  return `${COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`;
}

export function tokenOf(req: IncomingMessage): string | undefined {
  return cookiesOf(req).get(COOKIE_NAME);
}

export function currentUser(req: IncomingMessage): User | null {
  const token = tokenOf(req);
  if (!token) return null;
  const id = sessions.get(token);
  return id === undefined ? null : (findUser(id) ?? null);
}
