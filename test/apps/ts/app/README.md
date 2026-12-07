# Shelf

A small online bookshop: browse, search, cart and checkout. No framework and no runtime dependencies. Node runs the TypeScript directly.

Needs Node 24.2 or later.

```
npm install        # dev tools only (typescript)
npm start          # http://localhost:3000
npm test
npm run typecheck
```

Sign in as a demo user with `/login?as=1` (Ada), `/login?as=2` (Grace) or `/login?as=3` (admin).

## Layout

- `src/server.ts`: HTTP routes
- `src/db.ts`: in-memory data
- `src/catalog.ts`: search, paging, bestsellers
- `src/cart.ts`: cart, totals, checkout
- `src/orders.ts`: order lookup
- `src/session.ts`: sign-in sessions
- `src/render.ts`: HTML pages
- `src/files.ts`: cover images
- `src/dates.ts`: date helpers
- `config/`: per-environment settings
- `scripts/migrate.ts`: database migrations
