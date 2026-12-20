import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { bestsellers, pageCount, paginate, search } from "./catalog.ts";
import { addToCart, checkout, getCart } from "./cart.ts";
import { findBook, findUser } from "./db.ts";
import { readCover } from "./files.ts";
import { getOrder } from "./orders.ts";
import { renderBook, renderCart, renderHome, renderMessage, renderOrder, renderSearch } from "./render.ts";
import { SESSION_COOKIE, createSession, parseCookies, readSession, type Session } from "./session.ts";

const PORT = Number(process.env.PORT ?? 3000);
const PUBLIC_DIR = path.resolve(import.meta.dirname, "../public");

function send(res: ServerResponse, status: number, body: string | Buffer, type = "text/html; charset=utf-8"): void {
  res.writeHead(status, { "content-type": type });
  res.end(body);
}

function redirect(res: ServerResponse, to: string, headers: Record<string, string> = {}): void {
  res.writeHead(303, { location: to, ...headers });
  res.end();
}

async function readForm(req: IncomingMessage): Promise<URLSearchParams> {
  let raw = "";
  for await (const chunk of req) raw += chunk;
  return new URLSearchParams(raw);
}

function sessionOf(req: IncomingMessage): Session | null {
  return readSession(parseCookies(req.headers.cookie)[SESSION_COOKIE]);
}

export async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
  const url = new URL(req.url ?? "/", "http://localhost");
  const user = sessionOf(req);
  const parts = url.pathname.split("/").filter(Boolean);

  if (req.method === "GET" && url.pathname === "/") {
    return send(res, 200, renderHome(bestsellers(), user));
  }

  if (req.method === "GET" && url.pathname === "/style.css") {
    return send(res, 200, await readFile(path.join(PUBLIC_DIR, "style.css")), "text/css");
  }

  if (req.method === "GET" && url.pathname === "/search") {
    const q = url.searchParams.get("q") ?? "";
    const page = Number(url.searchParams.get("page") ?? "1") || 1;
    const results = search(q);
    return send(res, 200, renderSearch(q, paginate(results, page), page, pageCount(results.length), user));
  }

  if (req.method === "GET" && parts[0] === "book" && parts[1]) {
    const book = findBook(Number(parts[1]));
    if (!book) return send(res, 404, renderMessage("Not found", "We couldn't find that book.", user));
    return send(res, 200, renderBook(book, user));
  }

  if (req.method === "GET" && parts[0] === "covers" && parts[1]) {
    const img = await readCover(parts.slice(1).join("/"));
    if (!img) return send(res, 404, "Not found", "text/plain");
    return send(res, 200, img, "image/svg+xml");
  }

  if (req.method === "GET" && url.pathname === "/login") {
    const found = findUser(Number(url.searchParams.get("as")));
    if (!found) return send(res, 400, renderMessage("Sign in", "Unknown demo user."));
    const token = createSession(found);
    return redirect(res, "/", { "set-cookie": `${SESSION_COOKIE}=${token}; Path=/; HttpOnly; SameSite=Lax` });
  }

  if (!user) return redirect(res, "/login?as=1");

  if (req.method === "GET" && url.pathname === "/cart") {
    return send(res, 200, renderCart(getCart(user.uid).lines, user));
  }

  if (req.method === "POST" && url.pathname === "/cart/add") {
    const form = await readForm(req);
    const book = findBook(Number(form.get("bookId")));
    if (book) addToCart(user.uid, book);
    return redirect(res, "/cart");
  }

  if (req.method === "POST" && url.pathname === "/checkout") {
    const result = checkout(user.uid);
    if (!result.ok) return send(res, 400, renderCart(getCart(user.uid).lines, user, result.error));
    return redirect(res, `/orders/${result.orderId}`);
  }

  if (req.method === "GET" && parts[0] === "orders" && parts[1]) {
    const order = getOrder(Number(parts[1]), user);
    if (!order) return send(res, 404, renderMessage("Not found", "We couldn't find that order.", user));
    return send(res, 200, renderOrder(order, findBook(order.bookId), user));
  }

  return send(res, 404, renderMessage("Not found", "That page doesn't exist.", user));
}

if (import.meta.main || process.argv[1]?.endsWith("src/server.ts")) { // import.meta.main is false for .ts entries on Node 24.2
  createServer((req, res) => {
    handle(req, res).catch((err) => {
      console.error(err);
      send(res, 500, renderMessage("Something went wrong", "Please try again."));
    });
  }).listen(PORT, () => console.log(`Shelf on http://localhost:${PORT}`));
}
