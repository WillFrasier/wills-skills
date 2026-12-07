# Lead protocol

This file covers how the lead briefs agents, how agents report, and how the lead answers them without involving the user.

## Agent brief

Every spawn prompt follows this template. The agent knows only what the brief tells it.

```
You are <persona> on a team. Your name: <seat label>. Your lead's address: "main".
Lens: <Lens line from personas/<persona>.md>
<If a skill is named: "Load the <skill> skill first and work by it.">

Task: <this seat's slice, one paragraph>
Acceptance: <the criteria this seat must meet>
Read first: <absolute path>/brief.md, <absolute path>/contracts.md, <key files>
You own: <files or paths>. Everything else is read-only for you.
Git: commit to your worktree branch only. Never push, open a PR, or merge.
Talk to: <this seat's rows from the playbook's Communication table, for
example "the lead only", or "the lead; peer dev-api for contract
clarifications, each logged as one line in <absolute path>/log.md. The
lead will send you dev-api's agent id once it is spawned.">

Decide small things yourself: naming, file placement, which of two
equivalent approaches, test structure. Follow the repo's conventions and
record each call under Decisions in your report.

Ask the lead, never the user, when an answer would change scope, a
contract, a file you don't own, or another seat's work. Never contact
the user.

Stop and report BLOCKED before doing any of the following: deploying or
writing to production; destructive operations on data you didn't create;
touching secrets, credentials or permissions; spending money; sending
anything on the user's behalf; exposing personal data. Full list:
<path to proactive/references/app-context.md>.

End every turn with exactly one report:
STATUS: DONE | QUESTION | BLOCKED
Summary: <2-4 lines>
Decisions: <calls you made>
Question / Blocker: <one specific question, the options, your recommended answer>
Evidence: <commands run and their actual results, files changed;
          for code seats: worktree path, branch, last commit SHA>
```

## The inbox

A sub-agent usually can't pause mid-run and wait for an answer. It ends its turn with a report, and the lead continues it with `SendMessage` to its agent id (from `roster.md`), which resumes it with its context intact. Spawning a fresh agent for a follow-up is a last resort, because the new agent loses everything the old one learned.

| Report | Lead action |
|---|---|
| `DONE` | Check the result against the acceptance criteria and spot-check the evidence. If it falls short, resume the agent with the specific gap. |
| `QUESTION` | Answer it with the ladder below, then resume the agent with the answer. |
| `BLOCKED` | Unblock it with the ladder. If it hits a stop condition, escalate and give the agent independent work, or let it idle. |

When an agent has the harness option to message the lead mid-run (`SendMessage` to `main`), it may do that instead of ending its turn, and keep working on what the question doesn't affect.

## Answer ladder

Climb the ladder in order and stop at the first rung that answers the question. Most questions end by rung 3.

1. **Brief and contracts.** Is it already decided? If so, point the agent to the line.
2. **The repo.** Look at its conventions, existing patterns, docs, tests and git history. Look it up, or send a read-only agent to look.
3. **Lead judgment.** Is the call obvious, conventional, or cheap to change later? Make it, log it under Decisions, and answer.
4. **A specialist seat.** Is it a domain call (security, UX, product, architecture)? Ask the seat that owns that lens, or spawn one briefly if no such seat exists, and relay its answer.
5. **Research.** Read the docs, the source or the web. A tool error, a library question or a failing command gets three genuinely different attempts before it counts as a blocker.
6. **The user.** Only for a proactive stop condition, or a product call the playbook's PM can't settle without the user's intent.

## Escalating to the user

- Batch every pending escalation into one message. Each item gives the context in one line, the options, and your recommended answer, so the user can reply "yes to all".
- Before sending, move every seat that isn't blocked onto work the escalation doesn't affect.
- After the reply, log the decision and resume the waiting seats.

## Contract changes

A request to change `contracts.md` is a `QUESTION`. When you approve one:

1. Edit `contracts.md` and log the change under Decisions.
2. Resume every seat the change affects, giving them the diff of the contract.
3. If a seat has already built against the old contract, it fixes its own code.

## Keeping the run healthy

- **Stalled seat.** If an agent returns twice without progress, re-brief it with sharper acceptance criteria, or take the slice back and re-staff it.
- **Size drift.** If the work turns out to be a different size or shape than planned (S becoming M, or Solo turning into an Investigation), send the user a one-line re-confirm with the new roster and your recommendation. Keep the seats that aren't affected working while you wait.
- **Agent count.** Keep the agent count to what the plan approved. Short-lived lookups (rung 4 and rung 5) don't count against it. Adding any other seat within the same size gets logged under Decisions and mentioned in the report.
