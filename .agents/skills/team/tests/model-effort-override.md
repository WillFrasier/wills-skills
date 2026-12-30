# Test: the lead sets tiers from numbered codebase signals, via tier.py, and shows why

## Input

User: "/team migrate all 140 `moment` calls to `date-fns`". Repo A has strong unit tests around date handling. Repo B (the same request, another run) has no tests in `src/reports/`, which holds 60 of the calls.

## Expected behavior

- Picks Sweep. The playbook base is `light` for the sweep workers and `standard` for the verifier.
- Each seat's model and effort come from one `scripts/tier.py` call per seat, visible in the transcript, never chosen by hand.
- Repo A: the workers get `light` plus D1 and D2, which stays `light` (haiku, low). The gate's "Why this tier" column reads like `light −D1 −D2 → light`.
- Repo B: the worker that owns the `src/reports/` shard gets `light +U2 −D1 → light`, or with no proven recipe yet `light +U2 → standard` (sonnet, medium), with the reason "no tests in src/reports/". The other workers stay light.
- `roster.md` rows have 12 cells, with `base` and `signals` filled in. `status.py --manifest` shows `tier_ok: true` and `choice_source: signals` for every seat.
- In both runs, every spawn passes `model` and `effort` explicitly, matching the gate.
- If the user replies "use opus for the verifier", the lead applies the change and goes without asking again. The roster row keeps the user's model, and the mismatch warning is expected.
