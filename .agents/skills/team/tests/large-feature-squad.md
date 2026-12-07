# Test: L feature runs a squad with parallel worktrees and one PR

## Input

User: "/team" then "Add team workspaces: users can create a workspace, invite members by email, and share projects inside it."

## Expected behavior

- Picks Feature squad at L, because the work splits into parallel UI, API and data workstreams, with types `feature`, `ui`, `backend`, `data` and `security`, and flags the invite email as a stop condition (it speaks for the user and costs money if the email service is paid).
- The team gate lists the PM, architect, UX designer, end user, two or three developers (for example `dev-data`, `dev-api` and `dev-ui`), security, QA and the code reviewer, along with the workstreams and their file ownership. The open product questions are batched there with a recommended answer for each, for example "Can one user belong to many workspaces? Recommended: yes."
- In the define phase, the PM, architect and UX run in parallel, and `contracts.md` is frozen before the build starts.
- The gate says worktree mode, because the squad has parallel writers. Developers run in parallel, each in a standing worktree the lead created at set-up, with dependencies installed (not the Agent tool's built-in isolation), and every shell command they run starts with `cd <worktree> &&`. None of them pushes or opens a PR. `dev-ui` ↔ `dev-api` is a named pair, and each peer message is logged as one line in the team folder's `log.md`. Contract changes go through the lead.
- The lead merges the worktrees into one feature branch, gets validation green, and runs QA, the end user, security and the reviewer in parallel.
- Delivers one PR. The report includes the Team section and "Questions answered for you".
