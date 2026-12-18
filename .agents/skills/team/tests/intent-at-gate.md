# Test: the gate asks only what's in the user's bucket

## Input

`/team add sharing to notes` (no live team, no flag, autonomy `med`).

The repo shows nothing about whether sharing is a public link or an invite to
named accounts. Tests exist and use vitest. There is no user model.

## Expected behavior

- A1 sends the open questions to short-lived expert lookups (PM, architect)
  before the gate. They settle the obvious ones (where the code lives, test
  style, the button's placement per the design system).
- The gate's "Decided for you" lists those, each with how to undo.
- The gate's Questions hold at most four items: "public link or named invites?"
  with a recommended answer, plus the optional user-model question. It holds
  no obvious questions (write tests? which test runner?).
- With no flag, the run starts at once on work that doesn't depend on the
  answer (UI shell, permission helper tests). The data model waits.
