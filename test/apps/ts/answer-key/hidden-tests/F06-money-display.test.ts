import { test } from "node:test";
import assert from "node:assert/strict";
import { cookieFor, startServer } from "./_shared.ts";

test("F06 prices and totals show exactly two decimals", async () => {
  const { url, server } = await startServer();
  try {
    const book = await (await fetch(url + "/book/5")).text();
    assert.match(book, /\$16\.00/);
    const cookie = cookieFor(1);
    await fetch(url + "/cart/add", {
      method: "POST",
      headers: { cookie, "content-type": "application/x-www-form-urlencoded" },
      body: "bookId=6",
      redirect: "manual",
    });
    const cart = await (await fetch(url + "/cart", { headers: { cookie } })).text();
    assert.match(cart, /\$32\.39/);
    assert.doesNotMatch(cart, /\$\d+\.\d{3,}/);
  } finally {
    server.close();
  }
});
