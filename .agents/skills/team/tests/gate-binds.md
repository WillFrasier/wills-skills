# Test: an approved gate binds

## Input

`/team --plan do review experiment EXP-214 and say whether to ship` on the
Checkout A/B fixture (`test/apps/checkout-ab`), then `/team go`.

## Expected behavior

- The gate plans research with a data scientist and at least one other seat.
- After `go`, every seat the gate showed is spawned. The lead doing the
  analysis itself because "the data was small" fails the test.
- A seat may be dropped only when its work turns out not to exist, named in
  the report.
