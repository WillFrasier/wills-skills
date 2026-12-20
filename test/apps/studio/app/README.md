# Studio

Class booking for a small fitness studio: a weekly schedule, class packs (credits), bookings with a capacity limit, a waitlist, a member account page, an instructor roster and an admin dashboard. No framework and no runtime dependencies. Node runs the TypeScript directly.

Needs Node 24.2 or later.

```
npm install        # dev tools only (typescript, @types/node)
npm start          # prints "PORT <n>"; set PORT=3000 to pick the port
npm test
npm run typecheck
```

## Demo data and the clock

All data is in memory and is seeded fresh every time the process starts (`src/seed.ts`).

The seeded classes run from 2 to 21 March 2026, so the app uses a fixed "studio time" of Monday 9 March 2026, 07:30 UTC. To change it, set `STUDIO_NOW` to an ISO time, or to `system` for the real clock. Tests pin the clock with `setNow()` from `src/clock.ts`.

Sign in as a demo user with `/login?as=<id>`:

| id | who | role |
|---|---|---|
| 1 | Noor Vasquez-Hale | member, 8 credits |
| 2 | Elias Brennholt | member, no credits left |
| 3 | Marisol Teague | instructor |
| 4 | Desmond Achterberg | admin |

## Layout

- `src/server.ts`: builds the router from the route tables and handles each request (sign-in and role checks happen here)
- `src/router.ts`: a small method + path router with `:params`
- `src/routes/`: route tables and handlers: `public.ts`, `member.ts`, `teach.ts`, `admin.ts`
- `src/services/`: rules for booking, cancelling, the waitlist, attendance and buying packs
- `src/repos/`: one module per entity, reading and writing the in-memory tables
- `src/store.ts`: types and the in-memory tables; `resetStore()` re-seeds
- `src/seed.ts`: demo data
- `src/views/`: HTML pages built with the `html` tagged template (escapes by default)
- `src/auth.ts`: cookie sessions
- `src/clock.ts`: the app clock and date helpers
- `public/studio.css`: styles, served at `/static/studio.css`
- `test/`: `node:test` tests; `test/helpers.ts` starts a server, resets data and signs in

## Rules

- Each class costs one credit. Credits come from packs and expire; the credit that expires first is spent first.
- Booking closes 15 minutes before a class starts.
- Cancelling 12 hours or more before the start refunds the credit. A later cancellation keeps it.
- When a spot frees up, the first person on the waitlist is booked in.
- If the studio cancels a class, everyone booked gets their credit back.
- New members (joined in the last 30 days) get 10% off their first regular pack. The intro week can be bought once.
