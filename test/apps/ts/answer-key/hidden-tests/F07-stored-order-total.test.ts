import { test } from "node:test";
import assert from "node:assert/strict";
import { cookieFor, startServer } from "./_shared.ts";
import { orders } from "../src/db.ts";

test("F07 a placed order stores its total in whole cents", async () => {
  const { url, server } = await startServer();
  try {
    const cookie = cookieFor(2);
    const headers = { cookie, "content-type": "application/x-www-form-urlencoded" };
    await fetch(url + "/cart/add", { method: "POST", headers, body: "bookId=6", redirect: "manual" });
    await fetch(url + "/checkout", { method: "POST", headers: { cookie }, redirect: "manual" });
    const placed = orders[orders.length - 1];
    assert.equal(placed.bookId, 6);
    assert.equal(placed.total, 32.39);
  } finally {
    server.close();
  }
});
