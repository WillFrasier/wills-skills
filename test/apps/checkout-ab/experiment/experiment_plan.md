# EXP-214: checkout redesign — experiment plan

Signed off 2026-10-29 by product, data and engineering.

## Hypothesis
The one-page checkout (`checkout-v2`) raises the share of visitors who complete a purchase.

## Design
- Unit of randomisation: **user** (logged-in or cookie id), 50/50, sticky for the whole test.
- Population: all users who open the cart. Internal and QA accounts (`@shelf-internal.com`) are excluded from analysis.
- Exposure: logged client-side when the checkout page loads, by `checkout.js` (control) or `checkout-v2.js` (treatment), into `assignments.csv`.
- Start 2026-11-02. **Duration: 28 days**, to cover four full weekly cycles and the payday at month end. No early stopping.

## Metrics
- **Primary:** per-user conversion = users with at least one order ÷ users assigned. Two-sided test, α = 0.05.
- Secondary: revenue per user.
- Guardrail: checkout error rate (from server logs, reviewed separately).
- Minimum detectable effect: +0.5 percentage points absolute on a ~5% baseline, 80% power: about 29,000 users per arm.

## Decision rule
Ship if the primary metric is significantly positive at the end of the planned duration and no guardrail regresses. Segment cuts are exploratory only.
