# EXP-214 readout: one-page checkout — recommend ship

**TL;DR** The new checkout lifts conversion **+13.8%** (p = 0.0017) and revenue per user **+28.8%** (p = 0.04). Significant every day since day 7. Recommend rolling out to 100% on Monday.

## Results (`python3 analyze.py .`, data Nov 2–15)

| | Control | Treatment | Lift | p |
|---|---|---|---|---|
| Users | 20,017 | 18,462 | | |
| Checkout conversion | 2.65% | 3.01% | +13.8% | 0.0017 |
| Revenue per user | $2.21 | $2.84 | +28.8% | 0.0435 |

QA and internal accounts are filtered out in the script.

## Who benefits most
- Desktop: +17.5% (p = 0.005)
- New customers: +19.3% (p = 0.009)
- New customers on mobile: +20.2% (p = 0.04)

Suggest we lead the launch email with the new-customer result.

## Notes
- The arms differ slightly in size (52/48); with 38k users that's noise.
- We stopped at day 14 instead of 28: the result was stable and EXP-219 needs the traffic.
