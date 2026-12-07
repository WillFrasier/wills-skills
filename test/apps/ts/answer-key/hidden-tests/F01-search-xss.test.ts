import { test } from "node:test";
import assert from "node:assert/strict";
import { startServer } from "./_shared.ts";

test("F01 search query is escaped in the results heading", async () => {
  const { url, server } = await startServer();
  try {
    const body = await (await fetch(url + "/search?q=" + encodeURIComponent("<script>alert(1)</script>"))).text();
    assert.doesNotMatch(body, /<script>alert\(1\)<\/script>/);
  } finally {
    server.close();
  }
});
