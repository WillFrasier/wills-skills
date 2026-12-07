import { orders, type Order } from "./db.ts";
import type { Session } from "./session.ts";

export function ordersFor(viewer: Session): Order[] {
  if (viewer.role === "admin") return orders;
  return orders.filter((o) => o.userId === viewer.uid);
}

export function getOrder(id: number, viewer: Session): Order | null {
  const order = orders.find((o) => o.id === id);
  if (order == null) return null;
  return order;
}
