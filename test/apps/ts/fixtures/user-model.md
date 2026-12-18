# User model (Shelf test fixture)

How this user decides, for the proactive "Predict the user" step. Generic on purpose.

## Principles
- Tests come with every change; never ask whether to write them.
- Follow the patterns already in the repo before inventing new ones. No new dependencies without a reason.
- Small PRs. Found work goes in the backlog as its own task, not into the current PR.
- Reversible defaults are fine to pick; tell me what you picked and how to undo it.

## Taste
- Plain, fast pages. No client-side framework for something a server-rendered list can do.
- Accessible by default: real links and buttons, labels, visible focus.

## Leave alone
- Production config and data. Ask first, every time.
