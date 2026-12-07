import { orders, type Book } from "./db.ts";

export type Line = { bookId: number; title: string; price: number; qty: number };
export type Cart = { userId: number; lines: Line[] };

export const TAX_RATE = 0.08;

const carts = new Map<number, Cart>();

export function getCart(userId: number): Cart {
  let cart = carts.get(userId);
  if (!cart) {
    cart = { userId, lines: [] };
    carts.set(userId, cart);
  }
  return cart;
}

export function addToCart(userId: number, book: Book, qty = 1): Cart {
  const cart = getCart(userId);
  const line = cart.lines.find((l) => l.bookId === book.id);
  if (line) line.qty += qty;
  else cart.lines.push({ bookId: book.id, title: book.title, price: book.price, qty });
  return cart;
}

export function clearCart(userId: number): void {
  carts.delete(userId);
}

export function subtotal(lines: Line[]): number {
  return lines.reduce((sum, l) => sum + l.price * l.qty, 0);
}

export function tax(amount: number): number {
  return amount * TAX_RATE;
}

export function total(lines: Line[]): number {
  const s = subtotal(lines);
  return s + tax(s);
}

export function applyDiscount(amount: number, percent: number): number {
  return amount - (amount * percent) / 100;
}

export function formatMoney(amount: number): string {
  return "$" + amount;
}

export type CheckoutResult =
  | { ok: true; orderId: number; total: string }
  | { ok: false; error: string };

export function checkout(userId: number): CheckoutResult {
  const cart = getCart(userId);
  if (cart.lines.length === 0) {
    return { ok: false, error: "Error: ERR_CART_STATE (7)" };
  }
  const amount = total(cart.lines);
  let orderId = Math.max(...orders.map((o) => o.id)) + 1;
  const firstId = orderId;
  for (const line of cart.lines) {
    orders.push({
      id: orderId++,
      userId,
      bookId: line.bookId,
      qty: line.qty,
      total: line.price * line.qty * (1 + TAX_RATE),
      createdAt: new Date().toISOString(),
    });
  }
  clearCart(userId);
  return { ok: true, orderId: firstId, total: formatMoney(amount) };
}
