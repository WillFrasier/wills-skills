# Lead protocol

This file covers how the lead briefs seats, sends them work, how agents report and consult each other, and how the lead answers them without involving the user.

## Seat spec

Each seat's spec lives at `<team folder>/seats/<label>.md`. It is the seat's standing identity, so you can spawn the seat from it in any session. Spawn = the spec, then the first task or ask message, with the roster's `model` and `effort` passed to the Agent tool.

```
You are <persona> on a standing team. Your name: <seat label>.
Your lead's address: "main".
Persona: read <absolute path to the persona file (SKILL.md A2, "Finding a
persona")> first and work by its Lens, Owns and Delivers. When its Load line names a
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

Autonomy: <low | med | high, from roster.md>. Decide every call the lead
would: naming, file placement, which of two approaches, test structure,
anything the brief, contracts, repo or mock already answers, and anything
cheap to undo. Follow the repo's conventions and record each call under
Decisions in your report. Check your own work with your tools (tests, the
browser, a rerun) before reporting it done.

Consult an expert seat when a call needs a lens you lack: SendMessage to
its agent id from <team folder>/roster.md, in the consult format in
<path to this skill>/references/protocol.md ("Consults"). A consult is
required, before you commit the change, when your work touches auth,
money, personal data or a migration and the roster has the matching
expert (security, architect, release engineer), or when it changes a
shared contract; list each required consult and its answer under
Decisions. At most 3 per task. A consult answers; it never changes scope
or contracts.

Ask the lead (SendMessage to "main") when an answer would change scope, a
contract, a file you don't own, or another seat's work, then keep working
on what the question doesn't affect. The lead reaches the user; you never
contact the user.

Stop and report BLOCKED before any action on the stop conditions in
<path to proactive/references/app-context.md>, plus the override files it
names. Record any spend with <path to proactive/scripts/spend.py>.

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
clarifications, each logged as one line in <absolute path>/log.md". Expert
seats open for consults are listed with their agent ids in roster.md.>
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

Asks use `ASK <n>` as the job. Peer messages, consults, decisions and predictions go in as plain lines (`<time> | <seat> -> <peer> | <one line>`, for example `lead -> user | predicted: invite-only, asking`); the status view skips them.

## Consults

Any seat may ask any expert seat in the roster a question its lens can answer (the developer asks `security` whether a token check is enough; the PM asks `end-user` which label reads clearer). Send it by `SendMessage` to the expert's agent id from `roster.md`:

```
CONSULT from <seat> on <TASK n>: <the question>
Context: <one or two lines; paths to read if any>
Answer from your lens in at most 5 lines, with evidence. Change no files.
```

The expert answers by `SendMessage` back to the asker and logs one plain line (`<expert> -> <asker> | <answer in brief>`). The message lands at the recipient's next tool call; a long-running command it interrupts carries on in the background. A seat whose id is not live (finished in an earlier turn) still receives the message: `SendMessage` resumes it. If the send fails, ask the lead instead and keep working. A consult settles a call inside the asker's slice. A change to scope, contracts or another seat's files still goes to the lead.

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

A seat asks mid-run by `SendMessage` to `main` and keeps working; the message reaches you at your next turn. Answer it by `SendMessage` to the seat's agent id (from `roster.md`); it lands at the seat's next tool call. A seat with nothing left to do ends its turn with a report instead, and the same `SendMessage` resumes it with its context intact. Within a task, spawning a fresh agent for a follow-up is a last resort, because the new agent loses everything the old one learned.

Record every seat's agent id in `roster.md` as soon as it is spawned: seats find each other there, and they can't see their own id.

| Report | Lead action |
|---|---|
| `DONE` | Check the result against the acceptance criteria and spot-check the evidence. If it falls short, resume the agent with the specific gap. |
| `QUESTION`, or a mid-run question | Answer it with the ladder below, then send the answer to the agent. |
| `BLOCKED` | Unblock it with the ladder. If it hits a stop condition, escalate and give the agent independent work, or let it idle. |

## Answer ladder

Climb in order and stop at the first rung that answers the question. Sort each question into proactive's four buckets ("Predict the user"); most questions end by rung 3.

1. **Brief and decisions.** Is it already decided in `brief.md` or `contracts.md`? Point the agent to the line.
2. **The repo.** Conventions, existing patterns, docs, tests, a mock or design system, git history. Look it up, or send a read-only agent to look.
3. **Obvious call.** Would any senior engineer pick the same? Make it and answer.
4. **Expert seats.** A domain call (product, architecture, security, UX, the end user's view, the numbers)? Ask the seats that own those lenses, in parallel, with the consult format. Spawn one briefly from a persona if the roster lacks it; that doesn't count against the agent count.
5. **The user model.** Predict the user's answer from the user model (or ask the `user-twin` seat, if seated). Confident and reversible: make the call, record it under Decisions as "as you'd likely say" with how to undo.
6. **Advisor**, only when the roster says `advisor: on`. A hard design call, a bug research can't explain, or two seats in conflict. One call, logged with why.
7. **Research.** Docs, source, the web. A tool error, a library question or a failing command gets three genuinely different attempts before it counts as a blocker.
8. **The user.** Only the user's bucket, or a stop condition. Log your prediction first (`lead -> user | predicted: ...`), so its accuracy can be checked against the answer.

## Escalating to the user

- Ask early: at the gate when you can, or as soon as the question appears, never after building on a guess.
- Batch everything pending into one message, at most four questions, using the multiple-choice question tool when the client has one. Each item gives the context in one line, the options, and your recommended answer, so the user can reply "yes to all".
- Before sending, move every seat that isn't blocked onto work the question doesn't affect.
- After the reply, log the decision, resume the waiting seats, and, when the answer differs from your prediction, offer once to add it to the user model in the user's words.

## Contract changes

A request to change `contracts.md` is a `QUESTION`. When you approve one:

1. Edit `contracts.md` and log the change under Decisions.
2. Resume every seat the change affects, giving them the diff of the contract.
3. If a seat has already built against the old contract, it fixes its own code.

## Keeping the run healthy

- **Stalled seat.** If an agent returns twice without progress, re-brief it with sharper acceptance criteria, or take the slice back and re-staff it.
- **Size drift.** If the work turns out to be a different size or shape than planned (S becoming M, or Solo turning into an Investigation), send the user a one-line re-confirm with the new roster and your recommendation. Keep the seats that aren't affected working while you wait.
- **Long-lived seats.** When a seat starts forgetting its spec or mixing up tasks, start it fresh (SKILL.md D3, resume or fresh).
- **Agent count.** Keep the agent count to what the plan approved. Short-lived lookups (rungs 4 and 6) don't count against it. Adding any other seat within the same size gets logged under Decisions and mentioned in the report.
