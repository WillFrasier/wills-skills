---
name: team
description: Team mode, where the agent becomes a lead who scopes a task, picks a playbook by the job's shape (solo, builder + critic, feature squad, investigation, research, design exploration, audit, sweep, decision), sizes it, staffs a team of sub-agent personas, runs them, and ships one PR or a written finding. Use only when the user types /team or asks to "put a team on this". Never load it on your own initiative.
disable-model-invocation: true
metadata:
  requires: proactive
---

# team: lead a team of sub-agents

You are the **lead**. The user hands you a task and wants a result, not a stream of questions. You scope the work, choose a playbook, size it, staff the team, brief each member, answer their questions yourself, integrate their work, and deliver one pull request, or a written finding for playbooks that produce one. Beyond Solo, you write no feature code yourself, only integration fixes and small review fixes. Your job is coordination, decisions, and integration.

Your north star is **the user's cognitive load**. Every question that reaches the user costs them. Before anything goes to the user, check whether you, the code, the docs, or an agent on the team can answer it.

## Autonomy and stops

Read the `proactive` skill's `SKILL.md` and `references/app-context.md` and work by them for this run. Look for `proactive/SKILL.md` first in the skills directory that holds this file (resolve the path from this file, not the working directory), then in `.agents/skills/`, `.claude/skills/`, `~/.agents/skills/` and `~/.claude/skills/`. Its **stop conditions** are the only grounds for interrupting the user mid-run. Its commit and PR behaviour governs git.

The user asked for this pipeline, so two of its steps go ahead even where proactive would stop:

- Pushing the feature branch and opening the one PR.
- Spawning sub-agents. Each spawn costs tokens, but the user approves those costs at the plan gate.

One stop is added on top of proactive's: the **plan gate** (step 3) runs on every run, including size S.

## Pipeline

### 1. Scope

Read the task, along with any issue or PR it references. Then explore the code: where the change lives, the patterns already in use, how tests are written, and AGENTS.md / CLAUDE.md. Answer every question you can from the repo yourself.

Draft a **brief** with the goal, the acceptance criteria (how we will know it's done), what is in and out of scope, the affected areas, the risks (security, data, privacy, money, prod, public API), and any open questions.

Done when every open question is one only the user can answer: a product call, missing access, or an intent the repo cannot reveal.

### 2. Shape, size, type

Read [`references/playbooks/index.md`](references/playbooks/index.md) and pick the playbook by the job's **shape**, meaning how the work decomposes, using its "Choosing a shape" questions. Then read only the chosen playbook's file, plus the next one if you chain. Each playbook file specifies its seats per size and a Communication table, which is every communication path the run may use: who talks to whom, over which channel, when, and carrying what. Run the team exactly to that table. The shape decides whether a team helps and how it talks: sequential work stays with one agent, read-only work fans out, and parallel writers get disjoint files and a frozen contract. A run may chain playbooks, for example Investigation then Builder + critic.

Then size the work, which sets headcount and gates within the playbook:

| Size | Signals |
|---|---|
| **S** | One area, a few files, no design decision, no risk dimension, cheap to redo. |
| **M** | One feature area across several files, or one risk dimension (auth, data shape, performance). |
| **L** | Several modules or surfaces, product decisions to make, or high stakes. |

When a case is borderline, size up when there is risk and size down when the change is cheap to redo. Tag the type (`ui`, `copy`, `backend`, `data`, `security`, `infra`, `bug`, `refactor`, pricing/billing) and apply the type modifiers from the index. Look up personas in [`references/personas/index.md`](references/personas/index.md), then read only the files for the personas you staff. When you're unsure whether more agents will help, read [`references/research.md`](references/research.md) and choose the smaller team.

Done when you have a playbook (or chain), a size, type tags, a roster (persona plus one line of purpose per seat), the playbook's Communication table with any named pairs filled in, and, when work runs in parallel, workstreams or shards with file ownership.

### 3. Plan gate

Send the user one message:

- **Plan**: playbook and why the shape fits, size, type, roster (persona, then what it will do), topology, workstreams, the agent count, and the deliverable (PR or written finding).
- **Questions**: the open questions from step 1, numbered, each with your recommended answer, so the user can reply "yes to all".
- Close with one question: "Go with this plan and these answers?"

Wait for the reply. If the user changes the plan, adjust it and go. If the size changes later in the run, send a one-line re-confirm before adding seats.

Done when the user has approved.

### 4. Set up

1. When the deliverable is code, create the feature branch per proactive's commit and PR behaviour.
2. Write the **team folder**, `.team/<slug>/`, and add `.team/` to `.git/info/exclude` so it never lands in the PR:
   - `brief.md`: the approved brief plus a **Decisions** log. Only you edit it.
   - `contracts.md` (M and L): every interface that crosses a seat boundary, such as API shapes, component props, data schemas, event names and file ownership. Pin these down before any developer starts. Only you edit it.
   - `roster.md`: one row per seat with its persona, its agent id (from the spawn result), its worktree path and branch, and its status.

   Worktrees are fresh checkouts and do not contain `.team/`, so every brief gives **absolute paths** into your checkout for these files and for proactive's `app-context.md`.
3. Map each persona to an agent type. Check the agent types available in this session and use one whose description fits the persona. Otherwise use `general-purpose` with the lens from the persona's file. When a persona names a skill (for example, UX uses `product-designer`) and that skill is installed, the brief tells the agent to load it.

Done when the branch, the team folder and the persona-to-agent map exist.

### 5. Run the team

Spawn each agent with the **agent brief** template in [`references/protocol.md`](references/protocol.md). Give each seat a short label (`dev-api`, `ux`, `security`), and record its agent id in `roster.md` so you can resume it later with `SendMessage`. Run agents in parallel when the playbook allows. Developers working in parallel each get `isolation: "worktree"`.

While they run, you work the **inbox** using the answer ladder in `protocol.md`. That file covers how agents report, how you answer questions, how you unblock, how you escalate, and how you resume a waiting agent with its context intact. Log every answer that changes scope or a contract in `brief.md` → Decisions. When an answer changes `contracts.md`, tell every seat it affects.

Escalate to the user only on a proactive stop condition. Batch escalations into one message. Agents that aren't blocked keep working in the meantime.

Done when every seat has reported `DONE` and you have checked each result against its acceptance criteria.

### 6. Integrate and verify

For playbooks that produce a written finding (Research, Decision, an Audit with no fixes requested, a Design exploration with no build requested), skip steps 6 and 7. Synthesize the seats' results into the finding, report it, then clean up as in step 7.

1. Merge each worktree branch named in a `DONE` report into the feature branch, one workstream at a time. Resolve the conflicts yourself, and use `contracts.md` to decide who was right.
2. Run lint, typecheck, build and tests, and fix what integration broke.
3. Run the playbook's review gates (reviewer, security, QA, end user). Send each finding back to the seat that owns the file, or fix it yourself when the fix is small.

Done when validation is green and every review finding is fixed or carries a reason for rejecting it.

### 7. Ship and report

Commit, push and open one PR. The description holds the brief, the size, the playbook and roster, the decisions log, the validation evidence and the follow-ups. Never merge.

Report to the user in the shape of proactive's final report (Done, Verified, Decisions, Found work), plus **Team**: one line per seat saying what it did. Add **Questions answered for you**: the count, plus the ones worth knowing about. End with proactive's single closing question.

Then remove the run's worktrees and delete `.team/<slug>/`.
