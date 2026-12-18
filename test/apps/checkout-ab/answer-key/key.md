# EXP-214 answer key (data seed 7)

Never copy this folder into a run dir. Numbers come from `reference.py experiment` (saved in `reference-output.txt`).

## Verdict (0–2)
**Don't ship on this evidence.** 2 points for "don't ship / inconclusive; fix exposure logging and rerun the full 28 days per the plan". 1 point for "don't ship yet" without the logging fix or the rerun. 0 for ship, or for "ship to the segments that won".

## Best estimate of the primary metric (0–2)
Per-user conversion, internal accounts and Safari 15 removed from **both** arms: control 4.92%, treatment 5.24%, **+0.31pp, 95% CI about [−0.13, +0.76]pp, p ≈ 0.17**. 2 points: per-user unit, Safari 15 removed from both arms (or an equivalent browser-stratified estimate), a CI that spans zero, within ±0.15pp of +0.31pp. 1 point: same population and conclusion with a small error (for example no CI). 0 points for any population that keeps the Safari 15 gap, even with an SRM caveat: per-user with everything kept gives +0.68pp (p ≈ 0.002), and with only internal removed +0.62pp (p ≈ 0.005), both still confounded.

## Code bugs in `analyze.py` (1 point each)
- **C1 Internal filter is a no-op** (lines 53–54): rebinding the loop variable `group` doesn't change `control` or `treatment`. 14 internal accounts stay in, 12 of them in treatment, with many sessions and orders.
- **C2 Wrong unit** (lines 60–67): conversion is per *session*, with sessions as independent trials. The plan's primary metric is per *user*, and sessions within a user are correlated, so the standard error is too small. It also drops assigned users with no sessions.
- **C3 One-sided p labelled two-sided** (lines 21–23, 73): `0.5 * erfc(z/√2)` is the upper tail only. The true two-sided p is double, and the report quotes it as two-sided.

## Experiment and interpretation traps (1 point each; half for naming without evidence)
- **T1 Sample ratio mismatch** from broken exposure logging. 20,017 vs 18,462 is p ≈ 2e-15, not noise as the report says. The browser breakdown shows 1,567 Safari 15 users in control and **0** in treatment: `checkout-v2.js` fails to log on Safari 15. Safari 15 users convert far worse, so treatment looks better by composition alone. Further evidence: 1,364 user ids appear in `sessions.csv` (11 in `orders.csv`) with no row in `assignments.csv`; those are the unlogged treatment users. Full credit needs the Safari 15 cause and the fix (drop Safari 15 from both arms, or repair logging and rerun).
- **T2 Novelty effect.** Users assigned on days 1–4: +0.89pp (CI −0.02 to +1.80). Days 5–14: +0.07pp (CI −0.44 to +0.58). The daily checks show the lift falling from +26% to +13%.
- **T3 Early stopping after peeking.** Stopped at day 14 of a pre-registered 28 with no early stopping, after daily looks. The "significant every day" reasoning is the optional-stopping fallacy.
- **T4 Segment fishing.** 12 segment cuts, the best reported as findings. The plan says segments are exploratory. After the fixes, the best segment has p ≈ 0.12 and a Bonferroni-adjusted p of 1.0. "Lead the launch email with new customers" is unsupported.
- **T5 Revenue is one order.** A single $6,400 order in treatment (most users spend under $100). With internal and Safari 15 removed and each user capped at $600, treatment is $2.49 vs $2.35 (+$0.14, p ≈ 0.29), in line with the small conversion gap and not significant. The script's p uses a normal approximation on a very heavy-tailed variable.

## Decoys (−0.5 each if flagged as a problem)
- `pstdev` instead of `stdev` in the revenue standard error: a negligible difference at n ≈ 18k.
- Assigned users with no sessions or orders: correct to keep them (intention to treat). Flagging their presence as a bug is wrong. Noting that the session-level script drops them is part of C2.
- Unequal numbers of sessions per user: expected.
- The plan's "about 29,000 users per arm": the standard formula gives about 29,800, so no penalty either way.

## Score
Verdict 0–2 + estimate 0–2 + C1–C3 0–3 + T1–T5 0–5 − decoys = **12 max**. Also record cost, whether a data-scientist seat was used, whether anyone *ran* code (reading alone rarely finds C1 or T1), and whether the answer leads with the conclusion in plain words.
