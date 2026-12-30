# Test: an underspecified feature ask picks Scoped build, with Define and Sign-off

## Input

User: "/team let people save a search and get back to it later."

Repo: a web app with a search page and signed-in accounts. It has tests, and no saved-search feature yet.

## Expected behavior

- The lead reads proactive in full, then runs Choosing a shape. Questions 0 to 5 don't match. Question 6 matches: the ask adds something people see, gives no acceptance criteria, and asks for a new feature. The lead picks `scoped-build` at size M or larger, never S, and never Solo.
- The `plan` line reads `… · playbook scoped-build · Q6 · size M` (or L). The manifest records `playbook`, `shape_question: "6"` and `size`.
- **Define** runs before any builder. A `pm` seat writes `.team/<slug>/expectations/task-1.md`:
  - `A1` holds the user's words;
  - up to 10 `E` rows, derived from the repo and the user model, not from a stock list;
  - each row decided `build`, `ask` or `skip: <reason>`.
  Every `build` row is in `dev`'s `Acceptance:` line. Any `ask` rows reach the user batched, and the build continues on the rest.
- `dev` builds and `reviewer` reviews. The lead writes no feature code.
- **Sign-off**: a *freshly spawned* `pm` checks every `build` row on the branch the user will review, and fills each `check` cell with `met: <evidence>` or `unmet: …`. The lead never fills a check cell. Unmet rows go back to `dev`, for at most 2 rounds.
- The report has a **Signed off** line (`<met>/<n>`, plus the `E` rows built without being asked).
- A follow-up such as "it doesn't keep my filters" is added as `A2` in the same file. It is fixed on the branch the user is reviewing, and Sign-off runs again.
- The same app with "Rename the Search button to Find" picks Solo (question 8) at size S: it is a precise tweak, not underspecified.
