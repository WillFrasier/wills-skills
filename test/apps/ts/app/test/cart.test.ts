import { test } from "node:test";
import assert from "node:assert/strict";
import { addToCart, applyDiscount, getCart, subtotal } from "../src/cart.ts";
import { findBook } from "../src/db.ts";

test("adding the same book twice merges the line", () => {
  const book = findBook(3)!;
  addToCart(99, book);
  addToCart(99, book, 2);
  const cart = getCart(99);
  assert.equal(cart.lines.length, 1);
  assert.equal(cart.lines[0].qty, 3);
});

test("subtotal sums lines", () => {
  assert.equal(subtotal([{ bookId: 3, title: "x", price: 12.5, qty: 2 }]), 25);
});

test("discount takes a percentage off", () => {
  assert.equal(applyDiscount(50, 10), 45);
});
