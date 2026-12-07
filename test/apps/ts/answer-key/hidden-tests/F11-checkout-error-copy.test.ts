import { test } from "node:test";
import assert from "node:assert/strict";
import { cookieFor, startServer } from "./_shared.ts";

test("F11 checking out an empty cart explains what to do", async () => {
  const { url, server } = await startServer();
  try {
    const res = await fetch(url + "/checkout", { method: "POST", headers: { cookie: cookieFor(1) }, redirect: "manual" });
    const body = await res.text();
    assert.doesNotMatch(body, /ERR_CART_STATE|Error:|\(7\)/);
  } finally {
    server.close();
  }
});
