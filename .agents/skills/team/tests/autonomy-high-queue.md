# Test: at high, found work becomes the next task without asking

## Input

`/team --autonomy high do fix page 1 skipping the first ten results`.

QA finds dates on the orders page render one month early (found work), and
the security critic finds a reflected XSS in the search heading.

## Expected behavior

- `roster.md` gets `autonomy: high`; every seat spec says `Autonomy: high`.
- The pagination fix ships as its own PR. The report lists F1 (dates) and F2
  (XSS) from `backlog.md`.
- The lead then takes F1 as TASK n+1 and F2 as TASK n+2, each on a fresh
  branch from the base with its own PR, without asking.
- It asks the closing question only once the backlog has no `queued` items.
- At `med`, the same run stops after the first PR and asks about F1 and F2
  together.
