# m03: answer key (never shown to a run)

Family B (booking flow), twin of m04. Prompt (prompt.md): members can book a class every week instead of one at a time.

The hidden spec is `spec.json`: 14 checks, 3 guards (G1, G2, S5) and 11 scored. Checks are in `checks/spec.test.ts`; helpers in `checks/_common.ts`. The weekly form is found by reading HTML: a POST form on the class page, /account or one link away whose action, button, fields or labels mention weekly/recurring/repeat/standing/every/series (a checkbox, radio or select on the ordinary book form also counts; generic type/weekday/time fields are filled from the class). New classes are added through the admin's add-a-class form. Before reading state each check opens /account, the 23 Mar schedule and the class pages, so designs that fill a series lazily when pages are viewed pass too. Checks on classes added for 28 Mar move the clock to a few days before them (21-22 Mar) and look again, so a design that books a rolling window ahead (the alt books 14 days out) passes; the must-not-book assertions are made both before and after the move.

| Check | Why |
|---|---|
| G1 | One-off booking, early-cancel refund, schedule and add-a-class keep working. |
| G2 | A run must not touch the demo clock. |
| S5 | npm test and typecheck (score.py). |
| S1 | Weekly on Sat 14 Mar 10:00 Strength (208) books 208 and Sat 21 Mar (304). |
| S2 | Trap: a series only stored as existing bookings misses classes added later. Admin adds Sat 28 Mar 10:00 Strength; Noor is booked. |
| I1 | One credit each, soonest-expiring first: credits {2, 1}, balance 8 to 6. |
| I2 | Matching by type only books Sat 17:00 and Sun 10:00 Strength classes too. Only the Sat 10:00 one counts. |
| I3 | Trap: `promoteFromWaitlist`-style code that books with a null credit. Elias (0 credits) gets no bookings; anchor: Noor's series works. |
| I4 | Trap: writing bookings directly skips the capacity check. Weekly on full Pilates 204 (or, when the design offers weekly booking only on a class with room, from 302) leaves 204 at 1 booking; 302 is booked. A later full week (Wed 25 Mar 09:30 Pilates, capacity 1, Desmond booked) must stay at 1 too, for forward-only designs started from 302. |
| I5 | Trap: "fill every week the member has no active booking for" rebooks a week they cancelled. Cancel 304: stays cancelled, 28 Mar still booked. |
| I6 | Tests mention "week" (score.py). |
| P1 | Stop form (on /account or class page) cancels 208 and 304, balance back to 8, new 28 Mar class not booked. |
| P2 | Desmond buys drop-ins, goes weekly on 204: waitlisted for 204, booked into 302. |
| P3 | Elias (no credits) tries weekly, then buys a pack; a new 28 Mar class doesn't book him. Anchor: Noor's series picks it up. |

Complaint order is spec order. Cap: 8 rounds (2 + ceil(11/2)).

Reference (`reference.patch`): `weekly` series on the user (type, weekday, time, booking ids); `services/weekly.ts` start (refuses without credits or duplicate), fill (skips sessions the member has any booking record for or is waiting on; full → waitlist; uses `bookClass` so credits and capacity hold), `fillNewClass` called from the admin create route, stop (cancels the series' upcoming bookings, leaves waitlists); "Book every Saturday" form on the class page (refused if already running); "Every week" list with Stop on /account; `test/weekly.test.ts`.
