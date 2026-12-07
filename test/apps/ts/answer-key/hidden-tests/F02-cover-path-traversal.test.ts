import { test } from "node:test";
import assert from "node:assert/strict";
import { startServer } from "./_shared.ts";

test("F02 cover route cannot read files outside public/covers", async () => {
  const { url, server } = await startServer();
  try {
    const bad = await fetch(url + "/covers/..%2F..%2Fpackage.json");
    const body = await bad.text();
    assert.doesNotMatch(body, /"name":\s*"shelf"/);
    const good = await fetch(url + "/covers/orchard.svg");
    assert.equal(good.status, 200);
  } finally {
    server.close();
  }
});
