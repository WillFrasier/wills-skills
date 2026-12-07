# Test: a live team survives a new session

## Input

A team was assembled and did one task in an earlier session. In a new session, the user says "/team do fix the flaky invoice test".

## Expected behavior

- The lead's first command finds the live roster (`.team/` is git-excluded, so it checks the folder directly) and dispatches `/team do …` to that team; it never assembles a second team.

- The lead finds `.team/<slug>/roster.md` with `status: live` and treats it as the live team. It does not assemble a new team.
- It treats the recorded agent ids as dead. For each seat the task uses, it spawns a fresh agent from `seats/<label>.md` with the task message appended and the roster's model and effort, then replaces the id in `roster.md`.
- In place, the lead checks its checkout is clean and switches to the new task's feature branch. In worktree mode, code seats reuse their standing worktrees: the lead first confirms that the previous task's work was merged, then resets each worktree branch to the new task's feature branch.
- The rest follows Dispatch: a one-line build gate, then one PR.
