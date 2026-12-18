# proactive

Proactive mode: the agent owns a task like a senior engineer, does everything it can itself, and stops only at your configured stop conditions. Turn it on with `/proactive`; `team` loads it for every team run.

## What it does

- Sorts every question into four buckets: **obvious** (it decides), **predictable and reversible** (it decides, reports how to undo it), **yours** (taste, priorities, anything it can't predict; asked early and batched), and **hard stops** (always asked).
- Verifies its own work (tests, the browser, a rerun) before calling it done.
- Ends with a short report: Done, Verified, Decisions, Needs your eyes, Found work, and one question.
- When it stops, it says what is blocked, which stop it hit, and what it can do meanwhile. A stop on production, a deploy or a migration comes with a runbook: the exact command, the checks before it, the rollback command, and the signal that means roll back.

## Autonomy

`--autonomy low|med|high` sets the level for one run; `Level:` under `## Autonomy` in your config sets the default. The shipped default is `med`.

| Level | Decides itself | Spend approved in advance | Found work |
|---|---|---|---|
| `low` | obvious calls only | $0 | listed in the report |
| `med` | obvious, plus predictable-and-reversible | $5 per task, $20 per day | listed, asked about once at the end |
| `high` | as `med` | as `med` | queued and started as the next task ("Starting F<n> next. Say stop to halt."), until the queue is empty, a stop applies, or the day cap is reached |

Hard stops apply at every level: spending past the cap, production data, deploys, secrets and keys, CI or infrastructure beyond the task, weakened checks, destructive or irreversible actions, personal data, legal and licensing, your own real content, speaking or publishing for you, and other people's work. The full list is in [`references/app-context.md`](references/app-context.md).

## Your settings

These live outside the skill folder, so updates never touch them:

| File | What it holds |
|---|---|
| `~/.agents/proactive/config.md` | Overrides for every project: autonomy level, stop conditions, commit and PR behaviour. Copy any `##` section of `references/app-context.md` here and edit it; it replaces that section, except `## Stop conditions`, which only adds stops to the shipped ones. |
| `<repo>/.agents/proactive/config.md` | The same for one repo. Wins over the global file. |
| `~/.agents/user-model.md` | How you decide, so the agent can predict your answers. Template: [`references/user-model-template.md`](references/user-model-template.md). |
| `<repo>/.agents/local/user-model.md` | The same for one repo. `.agents/local/` is kept out of git (`.git/info/exclude`). |
| `~/.agents/proactive/spend.md` | Ledger of paid calls, and of each `team` task's model cost. `scripts/spend.py add\|today\|task` writes and totals it; `$PROACTIVE_SPEND_LEDGER` points it elsewhere. |

`references/app-context.md` holds the shipped defaults: leave it as is and override from the files above. On update, `scripts/install.sh` moves any edits you made to it into `~/.agents/proactive/config.md` once.

## Tests

- Behaviour cases: [`tests/`](tests/). Unit test: `python3 tests/test_spend.py`.
- Live runs: the [Shelf](../../../test/apps/ts/README.md) fixture, stages 8–10.
