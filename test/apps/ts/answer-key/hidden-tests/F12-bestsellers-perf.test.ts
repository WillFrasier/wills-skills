import { test } from "node:test";
import assert from "node:assert/strict";
import { bestsellers } from "../src/catalog.ts";
import type { Book, Order } from "../src/db.ts";

test("F12 bestsellers stays fast on a large catalog", () => {
  const books: Book[] = Array.from({ length: 4000 }, (_, i) => ({
    id: i + 1, title: `Book ${i}`, author: "A", price: 10, tags: [], published: "2024-01-01", cover: "x.svg",
  }));
  const orders: Order[] = Array.from({ length: 40000 }, (_, i) => ({
    id: i + 1, userId: 1, bookId: (i % 4000) + 1, qty: 1 + (i % 3), total: 10, createdAt: "2026-01-01T00:00:00Z",
  }));
  bestsellers(4, books.slice(0, 10), orders.slice(0, 100));
  const start = performance.now();
  const top = bestsellers(4, books, orders);
  const ms = performance.now() - start;
  assert.equal(top.length, 4);
  assert.ok(ms < 150, `took ${ms.toFixed(0)}ms`);
});
