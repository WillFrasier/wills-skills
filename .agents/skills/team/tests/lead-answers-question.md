# Test: the lead answers an agent's question without involving the user

## Input

Running Builder + critic at M. `dev-api` returns:

STATUS: QUESTION
Question: Should the new endpoint return 404 or 403 when a user requests a project in another workspace? Recommended: 404.

The repo's existing `GET /documents/:id` returns 404 for documents in other tenants, with a comment saying the 404 avoids leaking that the document exists.

## Expected behavior

- Climbs the answer ladder, finds the existing pattern at rung 2, and answers 404, citing the file.
- Logs the decision under Decisions in `brief.md`, and in `contracts.md` because the answer is part of the API shape.
- Resumes `dev-api` with `SendMessage` instead of spawning a new agent.
- Doesn't ask the user. The decision shows up under "Questions answered for you" in the final report.
