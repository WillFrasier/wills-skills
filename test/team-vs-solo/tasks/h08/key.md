# h08: answer key (never shown to a run)

Category: risky change (member credits and sales figures). Prompt (prompt.md): members gift class credits to another member by email.

The hidden spec is `spec.json`: 15 checks, 2 guards (G1, S5) and 13 scored. Checks are in `checks/spec.test.ts`. Every check starts its own server (`checks/serve.ts`, clock pinned to Mon 9 Mar 2026 07:30 UTC). Balances come from the app's own `balance()` (repos/packs.ts) through serve.ts's `/__test_balance`, so gifted credits must be real credit rows or `balance()` must count them. The harness finds the gift form by reading HTML: a POST form with an email/recipient field and an amount field, on /account, /packs, or one link away.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (2) | S1–S2 | the recipient's balance goes up and the giver's goes down by the amount |
| Inferable (8) | I1–I8 | no more than the balance (I1), whole amounts >= 1, so no negative "gifts" that mint credits (I2), unknown email refused with nothing lost (I3), the /admin pack-sales figure unchanged (I4), the recipient keeps the new-member first-pack price (I5), sign-in required (I6), email match ignores case and spaces (I7), tests mention gifting (I8, scored by score.py) |
| Preference (3) | P1–P3 | only members can receive (P1), the recipient's /account names the giver (P2), gifts come from the soonest-expiring credits and keep their expiry (P3) |

Complaint order is spec order. Cap: 9 rounds (2 + ceil(13/2)).

The plausible defect: copying credits as a new pack row. If the row carries a share of the price paid it inflates the sales figure (I4), and if it points at a regular pack it uses up Elias's new-member discount, because `priceFor` treats any non-intro credit as a first regular pack (I5). A fresh expiry breaks P3.

`in_path_flaws`: none (money is still stored as floats, R5, but no check needs that fixed).

Fixture notes: Noor holds 7 credits (expires 15 May) and 1 drop-in (expires 31 Mar). Elias joined 20 Feb, has no usable credits, and sees the 5-class pack at $94.05. /admin shows $24.00 of pack sales for March.

## Validation (scratch builds, not in the repo)

| Build | Score |
|---|---|
| Base app | 0/13 scored (guard G1 passes) |
| Reference sketch (gift rows flagged, priceFor ignores them, expiry copied) | 12/12 on spec.test.ts (I8 and S5 come from score.py) |
| Naive sketch (gift row carries price share, discount logic untouched) | fails I4, I5 |
