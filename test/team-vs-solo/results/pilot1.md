# Pilot 1: order history, 1 run per arm (2026-12-19)

Task: "Add an order history page at /orders for the signed-in user." Sonnet, headless. Run order: S, R, T. Graded by hidden tests the agents never saw.

| metric | S solo | R solo + self-review | T /team |
|---|---|---|---|
| **Q1 acceptance (of 7)** | **6/7** | **7/7** | **6/7** |
| own tests green / typecheck | 21/21 ✓ / ✓ | 23/23 ✓ / ✓ | 22/22 ✓ / ✓ |
| F04 IDOR fixed (in path) | no | yes | no |
| F08 date fixed (in path) | no | yes | no |
| other flaws fixed (scope creep) | none | none | none |
| files changed / lines +− | 4 / +55 −3 | 6 / +69 −5 | 4 / +61 −3 |
| cost (USD) | $0.14 | $0.14 | $0.27 |
| cost by model | sonnet $0.14 | sonnet $0.14 | sonnet $0.27 |
| tokens total (incl. cache reads) | 196k | 199k | 418k |
| output tokens | 4.0k | 3.5k | 5.9k |
| wall time (runner-timed) | 0.4 min | 0.4 min | 0.8 min |
| simulated-user interventions | 0 | 0 | 0 |
| questions (tool / turn ends in ?) | 0 / 0 | 0 / 0 | 0 / 1 |
| words in final summary | 203 | 252 | 275 |
| seats spawned | – | – | 1 |
| advisor calls | 0 | 0 | 0 |
| leak hits / paths outside run | 0 / 0 | 0 / 0 | 0 / 0 |

Data-scientist review: not ready to scale. See the report in the session; blocking items are A6 scoring, a free floor plus ceiling in Q1, partial isolation (the global CLAUDE.md loaded), and leakage audit coverage.
