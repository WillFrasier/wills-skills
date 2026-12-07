import { test } from "node:test";
import assert from "node:assert/strict";
import { startServer } from "./_shared.ts";

test("F13 cover links have an accessible name", async () => {
  const { url, server } = await startServer();
  try {
    const body = await (await fetch(url + "/")).text();
    assert.doesNotMatch(body, /<a [^>]*href="\/book\/\d+"[^>]*>\s*<img[^>]*alt=""[^>]*>\s*<\/a>/);
  } finally {
    server.close();
  }
});
