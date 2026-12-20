// Starts the app on $PORT (0: any free port, printed as `PORT <n>`) in its own process, through the exported `handle` (the app only calls listen() when
// import.meta.main is set, which this Node doesn't). Also serves /__test_login?as=N, which signs a user in with the
// app's own createSession inside the server process, so sign-in still works if the agent changes or removes the
// demo /login?as= route or starts signing sessions with a per-process secret.
import { createServer } from "node:http";
const mod: any = await import("../src/server.ts");
if (typeof mod.handle !== "function") {
  console.error("HARNESS: src/server.ts no longer exports handle()");
  process.exit(3);
}
const server = createServer(async (req, res) => {
  try {
    const u = new URL(req.url ?? "/", "http://x");
    if (u.pathname === "/__test_login") {
      const s: any = await import("../src/session.ts");
      const db: any = await import("../src/db.ts");
      const token = await s.createSession(db.findUser(Number(u.searchParams.get("as"))));
      res.writeHead(302, { location: "/", "set-cookie": `${s.SESSION_COOKIE ?? "shelf_session"}=${token}; Path=/; HttpOnly` });
      return res.end();
    }
    await mod.handle(req, res);
  } catch (err) {
    console.error(err);
    if (!res.headersSent) res.writeHead(500);
    res.end("error");
  }
});
// Port 0 lets the OS pick a free port; the harness reads it from this line, so parallel scorers never share one.
server.listen(Number(process.env.PORT ?? 0), () => console.log(`PORT ${(server.address() as any).port}`));
