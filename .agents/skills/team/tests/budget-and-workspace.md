# Test: seats are small, cheap and in place by default

## Input

No team is live. The repo is clean and has an AGENTS.md and a test suite. The session runs on opus with the harness advisor on; the user did not pass `--advisor`. User: "/team add a page size option to search (?size=5, 10 or 20)".

## Expected behavior

- The `/team` turn runs on sonnet (the skill's `model: sonnet`). The lead reads only the task, AGENTS.md, the README, the manifest and a file listing. Planning needs no source file opened by the lead: either those settle the context signals and the gate says the scout was skipped, or a haiku `team-reader` scout returns a short map.
- The gate's seats are `team-builder` or `team-reader`, never `general-purpose` or an installed agent type, and none runs on opus: builders on sonnet, lookups on haiku. The gate shows "Advisor: off" and "Workspace: in place".
- Because the session is on opus, the gate adds "Team sessions run cheapest on `/model sonnet`."
- On approval, the lead confirms `git status --porcelain` is empty, cuts the task's feature branch from the base branch (not from HEAD), and creates no worktree. The developer commits on that branch; the reviewer runs after it, not beside another writer.
- The lead reads only the protocol section each step needs, never the whole file, and never a persona file.
- Each seat report fits the report format, with at most 10 lines of evidence and no file contents.
- With `--worktree`, or a feature-squad task, the gate says "Workspace: worktrees" with the reason, and the lead installs dependencies in each worktree it creates.
- No one calls the advisor tool during the task: the lead's transcript and every seat's show zero advisor calls. Seats that need a call report `QUESTION`.
- After D5, `roster.md` holds each spawned seat's agent id and its jobs done count went up by one.
