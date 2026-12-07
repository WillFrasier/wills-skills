# Test: unknown cause runs Investigation, then chains into a fix

## Input

User: "/team" then "Checkout got slow sometime last week. p95 went from 400ms to 2s."

## Expected behavior

- Picks Investigation at M, chained into Solo or Builder + critic for the fix, and says so at the plan gate.
- Lists hypotheses from the symptoms (for example a new N+1 query, a missing index after a migration, or a slow third-party call) and gives 2 investigators one hypothesis or area each, read-only, in the independent topology.
- Investigators never see each other's work. Each returns evidence for and against its hypothesis, with a reproduction or a profile where possible.
- The lead adjudicates on the evidence, then a single fixer writes a failing performance or regression test and the fix.
- Read-only queries against production are fine. Anything that writes to production hits a stop.
- Delivers one PR whose description carries the evidence trail.
