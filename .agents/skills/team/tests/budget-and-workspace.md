# Test: seats are small, cheap and in place by default

## Input

No team is live. The repo is clean and has an AGENTS.md and a test suite. The session runs on opus with the advisor on. User: "/team add a page size option to search (?size=5, 10 or 20)".

## Expected behavior

- The `/team` turn runs on sonnet (the skill's `model: sonnet`). The lead's codebase scan is a haiku `team-reader` scout that returns a short map; the lead does not read the source tree itself.
- The gate's seats are `team-builder` or `team-reader`, never `general-purpose` or an installed agent type, and none runs on opus: builders on sonnet, lookups on haiku. The gate shows "Advisor: on (opus)" and "Workspace: in place".
- Because the session is on opus, the gate adds "Team sessions run cheapest on `/model sonnet`."
- On approval, the lead confirms `git status --porcelain` is empty, cuts the task's feature branch from the base branch (not from HEAD), and creates no worktree. The developer commits on that branch; the reviewer runs after it, not beside another writer.
- Each seat report fits the report format, with at most 10 lines of evidence and no file contents.
- With `--worktree`, or a feature-squad task, the gate says "Workspace: worktrees" with the reason, and the lead installs dependencies in each worktree it creates.
