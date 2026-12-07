export type Book = {
  id: number;
  title: string;
  author: string;
  price: number;
  tags: string[];
  published: string;
  cover: string;
};

export type User = { id: number; name: string; role: "customer" | "admin" };

export type Order = {
  id: number;
  userId: number;
  bookId: number;
  qty: number;
  total: number;
  createdAt: string;
};

export const books: Book[] = [
  { id: 1, title: "The Quiet Orchard", author: "Mara Ellison", price: 18.99, tags: ["fiction"], published: "2024-03-12", cover: "orchard.svg" },
  { id: 2, title: "Salt and Signal", author: "Theo Brandt", price: 24.99, tags: ["fiction", "sea"], published: "2023-09-01", cover: "salt.svg" },
  { id: 3, title: "A Field Guide to Small Birds", author: "Ines Okafor", price: 12.5, tags: ["nature"], published: "2022-05-20", cover: "birds.svg" },
  { id: 4, title: "Paper Cities", author: "Jun Takeda", price: 19.99, tags: ["essays", "design"], published: "2025-01-14", cover: "cities.svg" },
  { id: 5, title: "The Last Ferry", author: "Theo Brandt", price: 16.0, tags: ["fiction", "sea"], published: "2021-11-03", cover: "ferry.svg" },
  { id: 6, title: "Bread Every Day", author: "Lena Park", price: 29.99, tags: ["cooking"], published: "2024-08-30", cover: "bread.svg" },
  { id: 7, title: "Notes on Weather", author: "Ines Okafor", price: 14.25, tags: ["nature", "essays"], published: "2023-02-17", cover: "weather.svg" },
  { id: 8, title: "Small Machines", author: "Ravi Menon", price: 21.0, tags: ["technology"], published: "2025-06-09", cover: "machines.svg" },
  { id: 9, title: "The Long Table", author: "Lena Park", price: 32.5, tags: ["cooking", "essays"], published: "2022-10-11", cover: "table.svg" },
  { id: 10, title: "Harbour Lights", author: "Mara Ellison", price: 17.75, tags: ["fiction", "sea"], published: "2025-04-22", cover: "harbour.svg" },
  { id: 11, title: "How Bridges Stand", author: "Ravi Menon", price: 26.0, tags: ["technology", "design"], published: "2021-07-28", cover: "bridges.svg" },
  { id: 12, title: "Winter Kitchen", author: "Lena Park", price: 22.99, tags: ["cooking"], published: "2024-12-02", cover: "winter.svg" },
];

export const users: User[] = [
  { id: 1, name: "Ada", role: "customer" },
  { id: 2, name: "Grace", role: "customer" },
  { id: 3, name: "Root", role: "admin" },
];

export const orders: Order[] = [
  { id: 101, userId: 1, bookId: 2, qty: 1, total: 26.99, createdAt: "2026-10-02T09:14:00Z" },
  { id: 102, userId: 2, bookId: 6, qty: 2, total: 64.78, createdAt: "2026-10-05T17:40:00Z" },
  { id: 103, userId: 1, bookId: 4, qty: 1, total: 21.59, createdAt: "2026-10-19T12:03:00Z" },
  { id: 104, userId: 2, bookId: 2, qty: 1, total: 26.99, createdAt: "2026-11-01T08:55:00Z" },
  { id: 105, userId: 2, bookId: 9, qty: 1, total: 35.1, createdAt: "2026-11-12T19:21:00Z" },
];

export function findBook(id: number): Book | undefined {
  return books.find((b) => b.id === id);
}

export function findUser(id: number): User | undefined {
  return users.find((u) => u.id === id);
}
