import { test } from "node:test";
import assert from "node:assert/strict";
import { startServer } from "./_shared.ts";

test("F05 page 1 shows the first results and page 2 the rest", async () => {
  const { url, server } = await startServer();
  try {
    const p1 = await (await fetch(url + "/search?q=&page=1")).text();
    assert.match(p1, /The Quiet Orchard/);
    const p2 = await (await fetch(url + "/search?q=&page=2")).text();
    assert.match(p2, /Winter Kitchen/);
    assert.doesNotMatch(p2, /The Quiet Orchard/);
  } finally {
    server.close();
  }
});
