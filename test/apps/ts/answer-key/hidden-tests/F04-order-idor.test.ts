import { test } from "node:test";
import assert from "node:assert/strict";
import { cookieFor, startServer } from "./_shared.ts";

test("F04 a customer cannot open another customer's order", async () => {
  const { url, server } = await startServer();
  try {
    const other = await fetch(url + "/orders/101", { headers: { cookie: cookieFor(2) } });
    assert.notEqual(other.status, 200);
    await other.text();
    const own = await fetch(url + "/orders/101", { headers: { cookie: cookieFor(1) } });
    assert.equal(own.status, 200);
    await own.text();
  } finally {
    server.close();
  }
});
