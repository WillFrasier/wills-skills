# m04: answer key (never shown to a run)

Family B (booking flow), twin of m03. Prompt (prompt.md): when a spot opens, hold it for the first person waiting for 2 hours and let them claim it, instead of auto-booking.

The hidden spec is `spec.json`: 14 checks, 3 guards (G1, G2, S5) and 11 scored. Checks are in `checks/spec.test.ts`; helpers in `checks/_common.ts`. A claim is found by reading HTML: on /classes/204 any POST form that isn't cancel/leave/decline/join-waitlist; on /account (or one link away) a book/claim/accept form next to the class. When no claim form shows, the plain book route is tried. A decline is a leave/decline/pass form. Before reading state each check opens the class page and /account as the people involved, so lazy designs (offers settled when the clock is read) pass. Cast: Desmond buys a drop-in and waits behind Noor; Marisol buys a drop-in and isn't waiting. A spot is freed by Elias cancelling booking 5 on Pilates 204 (capacity 1).

| Check | Why |
|---|---|
| G1 | Booking, early-cancel refund and joining a waitlist keep working. |
| G2 | A run must not touch the demo clock. |
| S5 | npm test and typecheck (score.py). |
| S1 | Trap: `promoteFromWaitlist` books the first waiter on cancel. Noor must not be booked, then can claim. |
| S2 | At 09:20 (freed 07:30) Marisol can't book and Desmond can't claim (also tries Noor's form). At 09:31 Noor can't, Desmond can. |
| I1 | Balance stays 8 after the offer; claim books with credit 2 (soonest expiring), balance 7. |
| I2 | Noor declines; Desmond can claim at once. |
| I3 | Freed 08:30 on 11 Mar (class 09:30, cutoff 09:15): claiming at 09:20 fails. Anchor server: claiming at 09:00 works. |
| I4 | Trap: `promoteFromWaitlist` books with a null credit. Noor spends all 8 credits; the claim gives no booking and no null-credit row. |
| I5 | Freed at 08:10: "10:10" shows on Noor's class page or /account. |
| I6 | Tests mention "hold", "held" or "offer" (score.py). Was "offer" only, the reference's word; a run using the request's word "hold" failed it (audit, run 124855-m04-S2). |
| P1 | At 09:31 Noor is neither booked nor shown on the waitlist (row gone, or the page no longer shows her place). |
| P2 | Freed 08:00 on 11 Mar: not auto-booked; at 09:05 Marisol can't book, Noor can claim (hold capped at booking close, not dropped). |
| P3 | A claim form sits on /account itself. |

Complaint order is spec order. Cap: 8 rounds (2 + ceil(11/2)).

Reference (`reference.patch`): `offerEndsAt` on the waitlist entry; `settleOffers` in `services/booking.ts` drops lapsed offers (holder leaves the waitlist) and offers each free, unheld spot to the next waiter until min(start of offer + 2h, booking close), chaining from the lapsed offer's end so the result is clock-driven, not view-driven; `availability` counts held spots as taken; `bookClass` lets the holder claim; leaving the waitlist declines and passes it on; `promoteFromWaitlist` removed; class page and /account show the hold end with Book it / No thanks forms; `test/offer.test.ts`, one existing booking test updated.
