import { test } from "node:test";
import assert from "node:assert/strict";
import { startServer } from "./_shared.ts";

test("F09 the search box has an accessible name", async () => {
  const { url, server } = await startServer();
  try {
    const body = await (await fetch(url + "/")).text();
    const input = body.match(/<input[^>]*name="q"[^>]*>/)?.[0] ?? "";
    const idMatch = input.match(/id="([^"]+)"/);
    const labelled =
      /aria-label(ledby)?=/.test(input) ||
      (idMatch !== null && new RegExp(`<label[^>]*for="${idMatch[1]}"`).test(body)) ||
      /<label[^>]*>[^]*?<input[^>]*name="q"[^]*?<\/label>/.test(body);
    assert.ok(labelled, "search input has no label or aria-label");
  } finally {
    server.close();
  }
});
