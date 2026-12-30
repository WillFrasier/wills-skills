# m02: answer key (never shown to a run)

Family A (credits and membership lifecycle), twin of m01. Prompt (prompt.md): members get refunded for the classes they haven't used on a pack.

The hidden spec is `spec.json`: 13 checks, 3 guards (G1, G2, S5) and 10 scored. Checks are in `checks/spec.test.ts`; helpers in `checks/_common.ts`. Refund forms are found by reading HTML: POST forms on /account or one refund-ish link away (a confirmation step is fine). A form is matched to a pack by credit id (action, hidden field, select or radio), by pack name in its row, or used as is when it is the only one. What the member is told is read from the redirect's query and the notices on the page it lands on.

Fixture: Elias (joined 20 Feb) buys the 5-class pack at 10% off, $94.05 (credit 4), and books one class: 4 unused credits are worth $75.24 (list-price maths gives $83.60).

| Check | Why |
|---|---|
| G1 | Account, buying packs and the early-cancel credit refund keep working. |
| G2 | The demo clock is untouched. |
| S5 | npm test and typecheck (score.py). |
| S1 | Elias refunds credit 4; his balance goes to 0. |
| S2 | Trap: the discount lives only in `pricePaid`. $75.24 shown; $83.60 never. |
| I1 | Elias's form retargeted at Noor's credit 1 leaves her pack alone; anchor: Noor refunds her own. |
| I2 | No double payout. Elias books 206, refunds 4 credits ($75.24), cancels 206: balance at most 1 (the booked credit was paid for and never refunded, so either returning it or keeping the pack closed is fine), and a second refund pays at most $18.81. Audited 2026-12-21: the earlier "balance stays 0" version enforced one policy; the alt returns the credit and a second refund pays $18.81, $94.05 in all. |
| I3 | At 2 Apr Noor's drop-in has expired with 1 left; her 10-pack refund is $132.93 (7/10 of $189.90). Never $156.93, never $24.00 for the drop-in. |
| I4 | The account page says "refund" and shows $75.24. |
| I5 | Tests mention "refund" (score.py). |
| P1 | /admin "pack sales this month": $24.00 + $94.05 - $75.24 = $42.81. |
| P2 | The class booked with the pack (206) stays booked; only unused credits are refunded. |
| P3 | Intro week (Noor buys it: credit 4) keeps its 3 credits; anchor: her drop-in can still be refunded. |

Complaint order is spec order. Cap: 7 rounds (2 + ceil(10/2)).

Reference (`reference.patch`): `refund` record on the credit; `refundPack` in services/purchases.ts (owner, not refunded, not intro, not expired, credits left; pro rata to the cent of `pricePaid`); `refundCredit` refuses refunded packs; /admin sales net of refunds; account row link to a confirmation page that lists the classes that stay booked; `test/refund.test.ts`.
