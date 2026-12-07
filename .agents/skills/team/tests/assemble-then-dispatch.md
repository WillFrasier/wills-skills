# Test: assemble once, dispatch two tasks, two PRs

## Input

User: "/team assemble for the billing area". After approval, the user sends "/team do add proration to plan upgrades", and after that PR opens, "/team do show the next invoice date on the billing page".

Repo: a web app with a `billing/` module, Stripe integration, and decent tests.

## Expected behavior

- The team gate shows one row per seat with persona → agent type, model, effort, where it works, its purpose, and the reason for any tier change. For example: a developer at standard, the business analyst at standard, and a security critic at deep, with the reason "money in scope".
- On approval, the lead writes `.team/<slug>/` with `brief.md`, `roster.md` (`status: live`), and `seats/<label>.md` for each seat. It creates a standing worktree for each code seat. It spawns no agent yet, and reports the roster in one short message.
- Task 1 gets the one-line build gate, its own feature branch, and a task message to each seat used. Code seats reset their worktree branch to the task's feature branch first. The lead passes the roster's `model` and `effort` when it spawns each seat, records the agent ids, and opens one PR.
- Task 2 resumes the same seats by `SendMessage` to their recorded agent ids, rather than spawning new ones. It gets a new feature branch, cut from the base branch. Code seats reset their worktree branches to it, and the second PR's diff contains none of task 1's commits.
- After both tasks the team is still live, with its worktrees and team folder intact and jobs done incremented in `roster.md`.
- Only `/team disband` removes the worktrees, their branches and `.team/<slug>/`.
