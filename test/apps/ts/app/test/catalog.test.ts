import { test } from "node:test";
import assert from "node:assert/strict";
import { bestsellers, pageCount, search } from "../src/catalog.ts";

test("search matches author", () => {
  const titles = search("theo brandt").map((b) => b.title);
  assert.deepEqual(titles, ["Salt and Signal", "The Last Ferry"]);
});

test("search matches tag", () => {
  assert.equal(search("cooking").length, 3);
});

test("empty search returns everything", () => {
  assert.equal(search("  ").length, 12);
});

test("page count rounds up", () => {
  assert.equal(pageCount(12, 10), 2);
  assert.equal(pageCount(0, 10), 1);
});

test("bestsellers ranks by copies sold", () => {
  const top = bestsellers(2);
  assert.deepEqual(top.map((b) => b.title), ["Bread Every Day", "Salt and Signal"]);
  assert.equal(top[0].sold, 2);
});
