import type { Book } from "./db.ts";
import type { Line } from "./cart.ts";
import { formatMoney, subtotal, tax, total } from "./cart.ts";
import { deliveryEstimate, formatDate } from "./dates.ts";
import type { Session } from "./session.ts";
import type { Order } from "./db.ts";

export function esc(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// Changes on every restart so browsers pick up new CSS.
const ASSET_VERSION = Math.random().toString(36).slice(2, 8);

const FOOTER_HTML = `<footer><p>Shelf &middot; independent books since 2019 &middot; <a href="/">Home</a></p></footer>`;

export function layout(title: string, body: string, user: Session | null = null): string {
  const who = user ? `Signed in &middot; <a href="/cart">Cart</a>` : `<a href="/login?as=1">Sign in</a>`;
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)} · Shelf</title>
<link rel="stylesheet" href="/style.css?v=${ASSET_VERSION}">
</head>
<body>
<header><a class="brand" href="/">Shelf</a><nav>${who}</nav></header>
<main>
${body}
</main>
${FOOTER_HTML}
</body>
</html>`;
}

function searchForm(q = ""): string {
  return `<form class="search" action="/search">
<input name="q" value="${esc(q)}" placeholder="Search by title, author or topic">
<button>Search</button>
</form>`;
}

export function bookCard(b: Book): string {
  return `<li class="card">
<a href="/book/${b.id}"><img src="/covers/${encodeURIComponent(b.cover)}" alt=""></a>
<h3><a href="/book/${b.id}">${esc(b.title)}</a></h3>
<p class="author">${esc(b.author)}</p>
<p class="price">${formatMoney(b.price)}</p>
</li>`;
}

export function renderHome(featured: Book[], user: Session | null): string {
  return layout(
    "Home",
    `${searchForm()}
<h1>Bestsellers</h1>
<ul class="grid">${featured.map(bookCard).join("")}</ul>`,
    user,
  );
}

export function renderSearch(q: string, results: Book[], page: number, pages: number, user: Session | null = null): string {
  const prev = page > 1 ? `<a href="/search?q=${encodeURIComponent(q)}&page=${page - 1}">Previous</a>` : "";
  const next = page < pages ? `<a href="/search?q=${encodeURIComponent(q)}&page=${page + 1}">Next</a>` : "";
  return layout(
    "Search",
    `${searchForm(q)}
<h1>Results for ${q}</h1>
<ul class="grid">${results.map(bookCard).join("")}</ul>
<nav class="pager">${prev} <span>Page ${page} of ${pages}</span> ${next}</nav>`,
    user,
  );
}

export function renderBook(b: Book, user: Session | null): string {
  const arrives = formatDate(deliveryEstimate(new Date()));
  return layout(
    b.title,
    `<article class="book">
<img src="/covers/${encodeURIComponent(b.cover)}" alt="Cover of ${esc(b.title)}">
<h1>${esc(b.title)}</h1>
<p class="author">by ${esc(b.author)}</p>
<p class="price">${formatMoney(b.price)}</p>
<p>Order today, arrives by ${arrives}.</p>
<form method="post" action="/cart/add">
<input type="hidden" name="bookId" value="${b.id}">
<button>Add to cart</button>
</form>
</article>`,
    user,
  );
}

export function renderCart(lines: Line[], user: Session | null, error = ""): string {
  const rows = lines
    .map((l) => `<tr><td>${esc(l.title)}</td><td>${l.qty}</td><td>${formatMoney(l.price * l.qty)}</td></tr>`)
    .join("");
  const s = subtotal(lines);
  return layout(
    "Cart",
    `<h1>Your cart</h1>
${error ? `<p class="error">${esc(error)}</p>` : ""}
<table>
<thead><tr><th>Book</th><th>Qty</th><th>Price</th></tr></thead>
<tbody>${rows}</tbody>
</table>
<p>Subtotal: ${formatMoney(s)}</p>
<p>Tax: ${formatMoney(tax(s))}</p>
<p class="total">Total: ${formatMoney(total(lines))}</p>
<form method="post" action="/checkout"><button>Checkout</button></form>`,
    user,
  );
}

export function renderOrder(o: Order, b: Book | undefined, user: Session | null): string {
  return layout(
    `Order ${o.id}`,
    `<h1>Order ${o.id}</h1>
<p>${esc(b ? b.title : "Unknown book")} &times; ${o.qty}</p>
<p>Total: ${formatMoney(o.total)}</p>
<p>Placed ${formatDate(new Date(o.createdAt))}</p>`,
    user,
  );
}

export function renderMessage(title: string, message: string, user: Session | null = null): string {
  return layout(title, `<h1>${esc(title)}</h1><p>${esc(message)}</p>`, user);
}
