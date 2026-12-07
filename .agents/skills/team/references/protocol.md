# Lead protocol

This file covers how the lead briefs seats, sends them work, how agents report, and how the lead answers them without involving the user.

## Seat spec

Each seat's spec lives at `<team folder>/seats/<label>.md`. It is the seat's standing identity, so you can spawn the seat from it in any session. Spawn = the spec, then the first task or ask message, with the roster's `model` and `effort` passed to the Agent tool.

```
You are <persona> on a standing team. Your name: <seat label>.
Your lead's address: "main".
Persona: read <absolute path to this skill>/references/personas/<persona>.md
first and work by its Lens, Owns and Delivers. When its Load line names a
skill, read that skill's SKILL.md (look in ~/.claude/skills, ~/.agents/skills
and the repo's .claude/skills) under the condition the line gives; if it is
not installed, work from the lens alone.

Team folder: <absolute path>/.team/<slug>/ (brief.md, contracts.md, log.md)
Works in: <absolute path to the lead's checkout> (in place), or
          <absolute worktree path> on branch <team/<slug>/<label>>
          (worktree mode). Read-only seats add "read-only: never edit
          files".
Shell: your working directory resets between commands. Start every shell
command with `cd <the Works in path> &&`, and give file tools absolute
paths inside it.
Git: <code seats: "commit to the branch you are on only; never switch
     branches, push, open a PR, or merge."; read-only seats: "never commit,
     push, open a PR, or merge.">

You will get tasks and questions from the lead, one message at a time.
Between them you wait; keep what you learn about the codebase.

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
          for code seats: branch and last commit SHA. At most 10 lines,
          file:line references, never file contents>
```

## Task message

Sent at dispatch, by `SendMessage` to a live seat or appended to the spec when spawning.

```
TASK <n>: <title>
Sync first (code seats, worktree mode only): cd <worktree> && git switch
-C team/<slug>/<label> <task feature branch>. (The lead sends this only
after merging or deliberately discarding everything from your previous
task, so the reset loses nothing.)
Task: <this seat's slice, one paragraph>
Acceptance: <the criteria this seat must meet>
Read first: <absolute path>/brief.md (section "Task <n>"), contracts.md, <key files>
You own: <files or paths>. Everything else is read-only for you.
Talk to: <this seat's rows from the playbook's Communication table, for
example "the lead only", or "the lead; peer dev-api for contract
clarifications, each logged as one line in <absolute path>/log.md. The
lead will send you dev-api's agent id once it is spawned.">
```

## Log

`<team folder>/log.md` is the team's timeline, and the status view draws from it. Log every event as it happens with `python3 <skill dir>/scripts/log.py <team folder> <seat> <event> <job> <note>`, in the same shell call as the message or roster update. The script stamps the clock time; a typed time puts the chart wrong. It writes:

```
<time> | <seat> | <event> | <job> | <note>
2026-12-06T14:02:05Z | lead | plan | TASK 2 | page size
2026-12-06T14:02:11Z | dev | start | TASK 2 | page size
2026-12-06T14:09:40Z | dev | question | TASK 2 | allowed sizes?
2026-12-06T14:10:05Z | dev | answer | TASK 2 | 5, 10, 20
2026-12-06T14:21:30Z | dev | done | TASK 2 |
```

| Event | When |
|---|---|
| `plan` | you print a task's gate or open an ask (seat `lead`) |
| `start` | you send a seat a task or ask message, or spawn it with one |
| `answer` | you resume a seat after its question |
| `done`, `question`, `blocked` | the seat's report arrives |

Asks use `ASK <n>` as the job. Peer messages and decisions go in as plain lines (`<time> | <seat> -> <peer> | <one line>`); the status view skips them.

## Ask message and relay

```
QUESTION from the user: <verbatim>
Context: <one or two lines the seat needs; paths to read if any>
Answer from your lens only, in at most 5 lines, with evidence (file:line,
a command's output, or a source). Say "outside my lens" if it is. Change
no files. End with STATUS: DONE.
```

Relay to the user:

```
<seat> (<persona>): <answer in one or two lines>
<seat> (<persona>): ...
Lead: <your synthesis and recommendation>
Disagreement: <who differs, on what, and your call>   (omit if none)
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
5. **Advisor**, only when the roster says `advisor: on`. A hard design call, a bug research can't explain, or two seats in conflict. One call, logged with why.
6. **Research.** Read the docs, the source or the web. A tool error, a library question or a failing command gets three genuinely different attempts before it counts as a blocker.
7. **The user.** Only for a proactive stop condition, or a product call the playbook's PM can't settle without the user's intent.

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
- **Long-lived seats.** After about 5 jobs, or when a seat starts forgetting its spec or mixing up tasks, restart it: spawn a fresh agent from its spec, give it a 3-line summary of what it built, and replace its agent id in `roster.md`.
- **Agent count.** Keep the agent count to what the plan approved. Short-lived lookups (rung 4 and rung 5) don't count against it. Adding any other seat within the same size gets logged under Decisions and mentioned in the report.
