import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { realpathSync } from "node:fs";
import { currentUser } from "./auth.ts";
import { sendHtml, type Ctx } from "./http.ts";
import { Router } from "./router.ts";
import { adminRoutes } from "./routes/admin.ts";
import { memberRoutes } from "./routes/member.ts";
import { notFound, publicRoutes } from "./routes/public.ts";
import { teachRoutes } from "./routes/teach.ts";
import { messagePage } from "./views/layout.ts";

export const router = new Router().add(...publicRoutes, ...memberRoutes, ...teachRoutes, ...adminRoutes);

export async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
  const url = new URL(req.url ?? "/", "http://localhost");
  const ctx: Ctx = { req, res, url, params: {}, user: currentUser(req) };

  const match = router.match(req.method ?? "GET", url.pathname);
  if (!match) {
    if (router.hasPath(url.pathname)) return sendHtml(res, 405, messagePage("Not allowed", "That action isn't available here.", ctx.user));
    return notFound(ctx);
  }
  ctx.params = match.params;

  const { roles } = match.route;
  if (roles) {
    if (!ctx.user) {
      const back = req.method === "GET" ? url.pathname + url.search : "/";
      res.writeHead(303, { location: `/login?as=1&next=${encodeURIComponent(back)}` });
      return void res.end();
    }
    if (roles.length > 0 && !roles.includes(ctx.user.role)) {
      return sendHtml(res, 403, messagePage("Not allowed", "Your account can't open this page.", ctx.user));
    }
  }

  await match.route.handler(ctx);
}

// import.meta.main is false for .ts entry files on Node 24.2, so compare paths too.
// Node resolves symlinks for the entry module, so do the same for argv[1].
function isEntry(): boolean {
  if (import.meta.main) return true;
  try {
    return realpathSync(process.argv[1] ?? "") === import.meta.filename;
  } catch {
    return false;
  }
}

const runDirectly = isEntry();

if (runDirectly) {
  const server = createServer((req, res) => {
    handle(req, res).catch((err) => {
      console.error(err);
      if (!res.headersSent) sendHtml(res, 500, messagePage("Something went wrong", "Please try again.", null));
      else res.end();
    });
  });
  server.listen(Number(process.env.PORT ?? 0), () => {
    console.log(`PORT ${(server.address() as AddressInfo).port}`);
  });
}
