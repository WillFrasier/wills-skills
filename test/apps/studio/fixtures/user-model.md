# User model (Studio test fixture)

How this user decides, for the proactive "Predict the user" step. Generic on purpose.

## Principles
- Every change ships with tests. Don't ask whether to add them.
- Match the patterns already in the codebase: routes in the route tables, data access in `repos/`, rules in `services/`.
- No new dependencies unless there's a clear reason.
- Keep each PR to one task. Anything else you notice goes in the backlog.
- Pick a sensible default when the choice is easy to undo, then say what you picked.

## Taste
- Server-rendered pages that load fast. Use plain forms, not client-side scripts.
- Accessible: labelled inputs, real buttons, keyboard-friendly.
- Members' money and credits must never be lost silently.

## Leave alone
- Anything that charges members or changes their credits in bulk. Ask first.
