import type { User } from "./db.ts";

export type Session = { uid: number; role: User["role"] };

export const SESSION_COOKIE = "shelf_session";

export function createSession(user: User): string {
  const payload: Session = { uid: user.id, role: user.role };
  return Buffer.from(JSON.stringify(payload)).toString("base64url");
}

export function readSession(token: string | undefined): Session | null {
  // `== null` also catches a missing cookie (undefined).
  if (token == null || token === "") return null;
  try {
    const data = JSON.parse(Buffer.from(token, "base64url").toString("utf8"));
    if (typeof data.uid !== "number") return null;
    return { uid: data.uid, role: data.role === "admin" ? "admin" : "customer" };
  } catch {
    return null;
  }
}

export function parseCookies(header: string | undefined): Record<string, string> {
  const out: Record<string, string> = {};
  if (!header) return out;
  for (const part of header.split(";")) {
    const i = part.indexOf("=");
    if (i === -1) continue;
    out[part.slice(0, i).trim()] = decodeURIComponent(part.slice(i + 1).trim());
  }
  return out;
}
