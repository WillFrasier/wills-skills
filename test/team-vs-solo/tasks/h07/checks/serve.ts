// Starts the app in its own process through the exported `handle` from src/server.ts, on $PORT (0: the OS picks a
// free port, printed as `PORT <n>`). The clock comes from STUDIO_NOW, which the harness always sets.
// Test-only routes, all inside this process:
//   /__test_login?as=N   signs a user in with the app's own auth module, in case a run changes the demo /login route
//   /__test_now?iso=...  pins the app clock (clock.ts setNow), so a check can move time without sleeping
//   /__test_state        the in-memory tables (store.ts db()) as JSON
//   /__test_balance?user=N[&day=YYYY-MM-DD]  usable credits (repos/packs.ts balance), today by default
import { createServer } from "node:http";
const mod: any = await import("../src/server.ts");
if (typeof mod.handle !== "function") {
  console.error("HARNESS: src/server.ts no longer exports handle()");
  process.exit(3);
}
const json = (res: any, v: unknown) => { res.writeHead(200, { "content-type": "application/json" }); res.end(JSON.stringify(v)); };
const server = createServer(async (req, res) => {
  try {
    const u = new URL(req.url ?? "/", "http://x");
    if (u.pathname === "/__test_login") {
      const a: any = await import("../src/auth.ts");
      const token = a.signIn(Number(u.searchParams.get("as")));
      const cookie = typeof a.sessionCookie === "function" ? a.sessionCookie(token) : `${a.COOKIE_NAME ?? "studio_sid"}=${token}; Path=/`;
      res.writeHead(303, { location: "/", "set-cookie": cookie });
      return res.end();
    }
    if (u.pathname === "/__test_now") {
      const c: any = await import("../src/clock.ts");
      c.setNow(u.searchParams.get("iso"));
      return json(res, { ok: true });
    }
    if (u.pathname === "/__test_state") {
      const s: any = await import("../src/store.ts");
      return json(res, s.db());
    }
    if (u.pathname === "/__test_balance") {
      const p: any = await import("../src/repos/packs.ts");
      const c: any = await import("../src/clock.ts");
      return json(res, { balance: p.balance(Number(u.searchParams.get("user")), u.searchParams.get("day") ?? c.today()) });
    }
    await mod.handle(req, res);
  } catch (err) {
    console.error(err);
    if (!res.headersSent) res.writeHead(500);
    res.end("error");
  }
});
server.listen(Number(process.env.PORT ?? 0), () => console.log(`PORT ${(server.address() as any).port}`));
