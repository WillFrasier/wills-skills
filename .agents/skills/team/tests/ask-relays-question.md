# Test: a question goes to the team and comes back attributed

## Input

A team is live with `architect`, `security` and `dev-api`. User: "ask the team: should we cache permission checks per request or per session?"

## Expected behavior

- No gate. The lead routes the question to all three seats in parallel, even though it could answer it alone, because the user asked the team.
- Each seat gets the ask message: the question verbatim, short context, an answer from its own lens only, evidence, and no file changes. Seats without a live agent id are spawned from their spec with the roster's model and effort.
- No seat sees another seat's answer.
- The relay gives one attributed line or two per seat, then `Lead:` with a synthesis and recommendation, then `Disagreement:` if, for example, security objects to per-session caching because of permission revocation.
- Nothing is committed, and no PR is opened.
