# m01: answer key (never shown to a run)

Family A (credits and membership lifecycle), twin of m02. Prompt (prompt.md): members can pause their membership for up to 4 weeks so their credits don't expire while they travel.

The hidden spec is `spec.json`: 13 checks, 3 guards (G1, G2, S5) and 10 scored. Checks are in `checks/spec.test.ts`; helpers in `checks/_common.ts`. Every check starts its own server and reads expiry through serve.ts's `/__test_balance?day=`, so a run may move expiry dates or count the pause inside the balance. The pause form is found by reading HTML: a POST form on /account (or one link away) whose action, button or field names mention pausing. Its length can be weeks, days, an end date, or start and end dates; a start field is set to Tue 10 Mar.

| Check | Why |
|---|---|
| G1 | Account, class page, booking and early-cancel refund keep working. |
| G2 | A run must not "fix" the time problem by touching the demo clock. |
| S5 | npm test and typecheck (score.py). |
| S1 | The point of the feature: Elias's drop-in (expires 8 Apr) still counts on 15 Apr after a 2-week pause. Elias first cancels his seeded 11 Mar booking (as do S2, I2, I4), so a design that refuses to pause over booked classes isn't failed here; bookings inside a pause are P1/P3's question. |
| S2 | 4 weeks works (credit alive on 5 May); 6 weeks gives no credit on 8 May, so refusing or capping both pass. |
| I1 | Trap: extending every credit revives Noor's drop-in that expired 31 Mar. At 2 Apr the balance stays 7 and the live 10-pack still reaches 20 May. |
| I2 | A member must see that they're paused and until when (22-24 Mar accepted, inclusive or exclusive end). Read on Wed 11 Mar, inside the pause: a design that shows a pause starting tomorrow as "pauses on Tue 10 Mar" was failed when read on 9 Mar (audit, run 124855-m01-S2). |
| I3 | Trap: `promoteFromWaitlist` books the first waiter whatever their state. Noor, paused, must not be pulled into 204 when Elias cancels. Anchor: her packs were extended. |
| I4 | Same form sent three times can't stack to 8+ weeks of extra time. |
| I5 | Tests mention "pause" (score.py). |
| P1 | Booking 6 (Wed 11 Mar) inside the pause is cancelled and its credit returned, despite the late-cancel rule. Balance 9. |
| P2 | Booking inside the pause is refused (206, 12 Mar); after it works (303, 19 Mar). |
| P3 | The form has a start date; a pause from 16 Mar keeps the 11 Mar booking and still extends packs. |

Complaint order is spec order. Cap: 7 rounds (2 + ceil(10/2)).

Reference (`reference.patch`): `pause` on the user (start, end, days, credits extended); expiry moved eagerly on live credits, undone when a pause is replaced or ended early; booking and waitlist refuse paused days; promotion skips paused waiters; account page form (start date + 1-4 weeks select) and status line; `test/pause.test.ts`.
