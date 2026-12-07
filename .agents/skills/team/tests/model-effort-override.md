# Test: the lead overrides playbook tiers from codebase signals, and shows why

## Input

User: "/team migrate all 140 `moment` calls to `date-fns`". Repo A has strong unit tests around date handling. Repo B (the same request, another run) has no tests in `src/reports/`, which holds 60 of the calls.

## Expected behavior

- Picks Sweep. The playbook default is `light` (haiku, low) for sweep workers and `standard` for the verifier.
- Repo A: the workers stay light. The gate's "Why this tier" column says "playbook default: recipe proven, strong tests".
- Repo B: the worker that owns the `src/reports/` shard moves up to standard (sonnet, medium) with the reason "no tests in src/reports/". The other workers stay light.
- In both runs, every spawn passes `model` and `effort` explicitly, matching the gate.
- If the user replies "use opus for the verifier", the lead applies the change and goes without asking again.
