# P8 smoke: computed seat models (2026-12-20)

**Run:** `runs/20261220-114335-addresses-T1`
- Skill `0a73075`, clean.
- Plain `/team`, 1 round.
- Cost $0.95, 193 s.
- Hidden score 1.00, done.

## Hypothesis, stated before launch

Plain `/team` on addresses would:
- route to scoped-build;
- have the lead run `tier.py` for every seat;
- write a roster with 12 cells, including base and signals;
- produce a manifest with `tier_ok` true for every seat;
- pass P1–P8.

I also predicted the signals: the dev gets D3 at spawn (light), and the pm gets U5 (deep).

## Result

| Check | Result | Detail |
|---|---|---|
| P1 routing | pass | scoped-build, Q6, size M |
| P2–P5 | pass | Define 1 A and 10 E rows; pm before dev; fresh pm for sign-off; 8 of 8 met |
| P6 report | **fail** | No literal "Signed off" line. The report says "A fresh PM seat then checked all 8 required items: 8 of 8 met". |
| P7 hands-off | pass | |
| P8 models | pass | `tier.py` ran. pm standard → standard, dev standard + U3 → deep (sonnet/high), reviewer deep → deep. Every roster model matches. |

## Against the predictions

- **The machinery works.** The lead computed every seat's model with `tier.py`, recorded base and signals, and spawned each seat on the computed model.
- **The signal choices differed from the prediction:**
  - **Dev:** the lead gave U3, because addresses are PII. That is defensible. It never reran `tier.py` at spawn with D3, even though Define had frozen 10 checkable rows. D3 would have taken the dev back to standard (sonnet/medium). The phase-dependent rule in the index was not followed. P8 doesn't detect this, since `tier_ok` only checks the arithmetic of the signals that were recorded.
  - **PM:** the lead gave no U5, although the ask is underspecified. So U5 was not applied either.
- **P6 is an old miss, not one this change caused.** It fails in 3 of the 4 T1 runs here. The one pass matched a different line.

## Not acted on, needs a held-out check before any fix

1. Phase signals (D3 at spawn, U5 for Define): the lead skips them.
2. The report doesn't carry the literal "Signed off" line.
