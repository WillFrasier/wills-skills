# team

Team mode: the agent becomes a **lead** who assembles a standing team of sub-agent seats (each with a persona, model and effort), sends it tasks and questions, and relays one answer back. You talk only to the lead. Each build task ships one PR; questions come back as a written synthesis. Requires [`proactive`](../proactive/README.md), which sets autonomy and the hard stops.

## Using it

| You type | What happens |
|---|---|
| `/team <task>` | Assembles a team for the task and runs it. One gate covers both. |
| `/team do <task>` | Sends a task to the live team. |
| `/team ask <question>` | Each relevant seat answers independently; the lead relays and synthesises. |
| `/team assemble <goal>` | Builds a standing team without running anything. |
| `/team status [--all]` | Timeline of the latest job (or all jobs), with wall time and cost. |
| `/team add\|drop\|swap …` | Reshapes the roster. |
| `/team disband` | Cleans up the team folder and any worktrees; keeps feature branches. |

Flags, before the command: `--plan` (show the full gate and wait), `--go` (one-line gate, no wait), `--autonomy low|med|high`, `--worktree` (code seats get their own worktrees), `--playbook <name>` (use that playbook instead of choosing one; for experiments), `--seats <file>` (run exactly the seats in the file; for model comparisons).

Once a team is live, plain messages in the session go to it as follow-ups.

## How it works

- **Playbooks by job shape** decide who works and how they talk: research, decision, proposal, design exploration, investigation, audit, sweep, feature squad, builder + critic, solo. Migrations, deploys and production config always get a release-engineer critic. See [`references/playbooks/index.md`](references/playbooks/index.md).
- **Seats** run on sonnet or haiku by tier; opus only when you ask for it. Seats spawn as `team-builder`, `team-reader` or `team-end-user` (browser only), installed into `~/.claude/agents/`.
- **Seats decide what the lead would**, consult expert seats directly (required for auth, money, personal data, migrations and shared contracts when the expert is on the roster), and ask the lead mid-run. Only the lead talks to you.
- **At `high` autonomy**, found work goes to `backlog.md` and becomes the next task automatically, each with its own PR, until the queue is empty, a stop applies, or the day's spend cap is reached. Each task's cost is recorded in proactive's spend ledger.

## Where things live

| Path | What |
|---|---|
| `.team/<slug>/` in your repo | Team state: `roster.md`, `brief.md`, `contracts.md`, `seats/`, `log.md`, `backlog.md`. Git-excluded, so a new session resumes the team. |
| `references/personas/` | Shipped personas (developer, architect, PM, security, QA, end user, release engineer, data scientist, and more). |
| `~/.agents/team/personas/` | Personas you saved, for every project. |
| `<repo>/.agents/team/personas/` | Personas committed with one repo. |

The lead can write a missing persona mid-run and offers to save it to one of the last two.

## Tests

- Behaviour cases: [`tests/`](tests/). Unit tests: `python3 tests/test_*.py`.
- Live runs: [Shelf](../../../test/apps/ts/README.md) (behaviour), [PawBox](../../../test/apps/pawbox/README.md) (analysis quality), [Checkout A/B](../../../test/apps/checkout-ab/README.md) (data science).
