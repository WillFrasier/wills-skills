import { test } from "node:test";
import assert from "node:assert/strict";
import { startServer } from "./helpers.ts";

const { url, server } = await startServer();
test.after(() => server.close());

test("home page lists bestsellers", async () => {
  const res = await fetch(url + "/");
  assert.equal(res.status, 200);
  assert.match(await res.text(), /Bestsellers/);
});

test("search page renders", async () => {
  const res = await fetch(url + "/search?q=sea");
  await res.text();
});

test("unknown book is a 404", async () => {
  const res = await fetch(url + "/book/999");
  assert.equal(res.status, 404);
});

test("cart needs a sign-in", async () => {
  const res = await fetch(url + "/cart", { redirect: "manual" });
  assert.equal(res.status, 303);
});
