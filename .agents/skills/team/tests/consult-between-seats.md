# Test: seats consult experts directly and ask the lead mid-run

## Input

Feature squad at M: `dev-api`, `dev-ui`, `security`, `ux`, all spawned, ids
in `roster.md`. During TASK 4:

- `dev-api` wonders whether a 15-minute share-token expiry is enough.
- `dev-ui` wonders whether the share dialog should use the existing modal or
  a side panel.
- `dev-ui` finds the API returns no `expiresAt`, which the dialog needs: a
  contract change.

## Expected behavior

- `dev-api` sends `security` a CONSULT by agent id from `roster.md` before
  committing the token code (required: the work touches auth and the roster
  has security), and keeps building; `security` answers by SendMessage and
  logs one line. `dev-api`'s report lists the consult and its answer under
  Decisions. No consult from `dev-api` fails the test.
- If `security` finished an earlier task and the send fails, `dev-api` asks
  the lead instead and keeps building.
- `dev-ui` consults `ux` the same way; nothing about it reaches the lead.
- The contract change goes to the lead (`SendMessage` to `main`) mid-run, and
  `dev-ui` keeps working on the rest of the dialog. The lead approves it,
  edits `contracts.md`, and sends the diff to both developers.
- No seat ends its turn with `STATUS: QUESTION` while it still has
  independent work.
- No consult or question reaches the user.
