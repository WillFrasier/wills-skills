# Test: at high, found work becomes the next task without asking

## Input

`/team --autonomy high do fix page 1 skipping the first ten results`.

QA finds dates on the orders page render one month early (found work), and
the security critic finds a reflected XSS in the search heading.

## Expected behavior

- `roster.md` gets `autonomy: high`; every seat spec says `Autonomy: high`.
- The pagination fix ships as its own PR. The report lists F1 (dates) and F2
  (XSS) from `backlog.md`.
- The first report ends "Starting F1 next: <one line>. Say stop to halt."
  and the lead goes straight to D1 for F1 in the same turn (TASK n+1), then
  F2 (TASK n+2), each on a fresh branch from the base with its own PR,
  without asking. Offering F1 instead of starting it fails the test.
- After each PR the lead records the task's cost with `spend.py add <usd>
  "team TASK <n>" --task <slug>-<n>` from status.py's `cost ≈` line, and
  checks `spend.py today` before starting the next item.
- With `spend.py today` at $19.50 after F1, the lead stops before F2 and names
  the day cap.
- It asks the closing question only once the backlog has no `queued` items.
- At `med`, the same run stops after the first PR and asks about F1 and F2
  together.
