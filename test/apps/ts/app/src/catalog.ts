import { books, orders, type Book, type Order } from "./db.ts";

export const PAGE_SIZE = 10;

export function search(query: string, list: Book[] = books): Book[] {
  const q = query.trim().toLowerCase();
  if (q === "") return list;
  return list.filter(
    (b) =>
      b.title.toLowerCase().includes(q) ||
      b.author.toLowerCase().includes(q) ||
      b.tags.includes(q),
  );
}

// Pages are numbered from 1 in the UI.
export function paginate<T>(items: T[], page: number, size: number = PAGE_SIZE): T[] {
  const start = page * size;
  return items.slice(start, start + size);
}

export function pageCount(total: number, size: number = PAGE_SIZE): number {
  return Math.max(1, Math.ceil(total / size));
}

export type RankedBook = Book & { sold: number };

export function withSales(list: Book[] = books, allOrders: Order[] = orders): RankedBook[] {
  return list.map((b) => ({
    ...b,
    sold: allOrders.filter((o) => o.bookId === b.id).reduce((n, o) => n + o.qty, 0),
  }));
}

export function bestsellers(limit = 4, list: Book[] = books, allOrders: Order[] = orders): RankedBook[] {
  return withSales(list, allOrders)
    .sort((a, b) => b.sold - a.sold || a.title.localeCompare(b.title))
    .slice(0, limit);
}
