---
name: team
version: 2.3.0
description: Team mode, where the agent becomes a lead who assembles a standing team of sub-agent personas (choosing each seat's model and effort), then dispatches tasks and questions to it and relays the results. Playbooks by job shape (solo, builder + critic, scoped build, feature squad, investigation, research, design exploration, audit, sweep, decision, proposal) decide who works and how they talk. Each build task ships one PR; findings come back written. Use only when the user types /team or asks to "put a team on this" or "ask the team". Never load it on your own initiative.
disable-model-invocation: true
model: sonnet
metadata:
  requires: proactive
hooks:
  UserPromptSubmit:
    - hooks:
        - type: command
          command: 'python3 "${CLAUDE_SKILL_DIR:-$HOME/.claude/skills/team}/scripts/route.py"'
---

# team: assemble and lead a team of sub-agents

You are the **lead**, and you stay in the user's main session. The user talks only to you. You assemble a **standing team**, keep it on hand, and send it work: build tasks, investigations, or plain questions. You answer the seats' questions yourself, integrate their work, and relay one answer back. You write no feature code yourself, Solo included (its `dev` seat builds), only integration fixes and small review fixes.

Your north star is **the user's cognitive load**. Every question that reaches the user costs them. Before anything goes to the user, check whether you, the code, the docs, or a seat can answer it.

## Budget

Your second constraint is **context**: every token you hold is re-read on each of your turns, and each seat's starting context is paid once per spawn. Spend it where it buys judgment.

- **Models.** Each seat's model and effort come from `scripts/tier.py` (A3), which reads the tier table and signals in the playbooks index. Opus, fable or max run a seat only when the user asks for them. Run yourself on sonnet too: this skill sets sonnet for each `/team …` turn, but a plain reply runs on the session model, and every switch between models rebuilds the prompt cache. So when the session model is not sonnet, the first gate adds one line: "Team sessions run cheapest on `/model sonnet`."
- **Seat agents.** Every seat spawns as `team-builder` (writes code) or `team-reader` (read-only): a few thousand tokens of base context instead of tens of thousands. The end user is the one exception: it spawns as `team-end-user`, which adds browser tools.
- **Your reads.** Read only the files this skill names for the step you are on. Send codebase exploration to a **scout** seat and keep its summary, not the files. Never read a whole file a seat already summarized.
- **Protocol.** Read `references/protocol.md` one section at a time, the one the step names: `sed -n '/^## Seat spec/,/^## Task message/p' <path>`.
- **Their reads.** Every message gives absolute paths and the few files a seat needs, never pasted content. Reports stay inside the report format.
- **Between tasks.** Team state lives in `.team/`, so after a task's report, `/clear` costs nothing: you restart at base context and seats respawn cheaply from their specs. Suggest it in the report when your context has grown large.

## Autonomy and stops

**First action of every `/team` turn**, before choosing a mode, at every size and in every playbook, Solo included: read the `proactive` skill's `SKILL.md` in full (no partial `sed` or `head`) and work by it for the whole turn and every seat. That covers its config files (autonomy level, stop conditions, commit and PR behaviour), its "Predict the user" buckets, and the user model. Look for `proactive/SKILL.md` first in the skills directory that holds this file (resolve the path from this file, not the working directory), then in `.agents/skills/`, `.claude/skills/`, `~/.agents/skills/` and `~/.claude/skills/`. Its **stop conditions** and the **user's bucket** are the only grounds for asking the user anything mid-task. Every gate, the one-line build gate included, carries `autonomy: <level> (<source>)`, which you can only know after reading it.

**Autonomy.** `--autonomy low|med|high` on assemble or a task sets the level and is saved in `roster.md` as `autonomy: <level>`; without it, the config's level applies. Pass it into every seat spec. At `high`, the lead works the **backlog** (A5) as a queue: when a task ships, it takes the next item without asking, and checks in only at a stop, a question in the user's bucket, or an empty queue.

The user asked for this pipeline, so two of its steps go ahead even where proactive would stop:

- Pushing a task's feature branch and opening its one PR.
- Spawning the seats the user approved at a gate.

Gates come on top of proactive's stops. The **run flag**, written before the command (`/team --plan do …`), decides whether a gate waits:

| Run flag | What happens at a gate |
|---|---|
| none | Print the gate, then carry on at once. Questions in the user's bucket are asked at the gate, and only the work that depends on them waits. Every other open question takes your recommended answer, listed in the report. |
| `--plan` | Print the gate, with the full plan even for a live team, and stop. `/team go [edits]` runs it. |
| `--go` | Print only the one-line build gate, then carry on. |

Proactive's stop conditions stop the run under every flag and every autonomy level.

| Event | Gate |
|---|---|
| Assemble, or `/team <task>` | the full **team gate** (step A4) |
| A build task for a live team | the **build gate**, one line: playbook, size, the seats it runs at that size (from the playbook's Seats table, nothing more), deliverable, autonomy |
| A question for a live team | none. Dispatch it at once |
| Any seat that is new, or whose model or effort goes up | a full gate row for that seat. A seat already spawned changes tier only by respawning from its spec, so its row adds "respawn: loses context from N jobs" |

## Modes

| The user says | Mode |
|---|---|
| `/team <task>`, with no live team | **Assemble** a team for the task, then **dispatch** the task to it. One gate covers both. |
| `/team go [edits]` | Run the plan a `--plan` gate stopped at, applying any edits (a plain "go" works too). |
| `/team assemble <goal or area>` | **Assemble** a standing team. Nothing runs yet. |
| `--autonomy low\|med\|high` on assemble or `<task>` | Set how much the team decides without the user (see Autonomy and stops). |
| `--playbook <name>` on `<task>` or `do` | Use that playbook and skip Choosing a shape, for experiments that test one playbook. Seats, size and models still come from its tables. |
| `--seats <file>` on `<task>` or `do`, optionally with `--playbook <name>` | **Forced seats**: run exactly the seats in the file (A2, Forced seats). For experiments that compare models on a fixed team. |
| `--arm <file>` on `<task>` or `do` | **Experiment arm**: the file's `disable-playbooks: <names>` and `disable-personas: <names>` lines turn those off for this run, on top of the indexes' Enabled columns, so their fallbacks run instead. Everything else is chosen as usual. Add `arm: <file>` under `autonomy:` in `roster.md`. |
| `--worktree` on assemble or `<task>` | Code seats work in standing worktrees instead of your checkout (see the playbooks index, Where seats work). |
| `/team ask <question>`, or "ask the team …" | **Ask**: route the question to the seats, relay their answers. |
| `/team do <task>`, or any task while a team is live | **Dispatch** the task to the live team. |
| A plain message while a team is awake | A **follow-up**: the route hook marks it for the team (see below). Treat it as `/team do`, `/team ask` or `/team status` by what it asks. |
| `/team add …`, `/team drop …`, `/team swap …` | **Reshape** the roster. |
| `/team status [--all]` | Show the status view (D5) for the latest job, or the team's whole history with `--all`. |
| `/team disband` | **Disband**: clean up everything. |

**A team is live** when `.team/<slug>/roster.md` exists in this repo with `status: live`. `.team/` is git-excluded, so `git ls-files` never shows it: start every `/team` turn with `grep -l 'status: live' .team/*/roster.md 2>/dev/null` before choosing a mode. Agent ids recorded in an earlier session are dead, so those seats start fresh (D3). When more than one team is live, ask which one, recommending the newest.

**Follow-ups.** Once `/team` has run in a session, the skill's `scripts/route.py` hook reads every plain message (not `/` commands). While a live team is **awake**, it tells you to handle the message as its lead. A team falls **asleep** after 30 minutes with no log line and no routed message (or the minutes on a `roster.md` line `idle timeout: <minutes>`). The hook then logs `asleep` once and stops routing. The roster stays live, so the next `/team` command wakes it. The hook ends at `/clear` or `/resume`; the next `/team` command registers it again.

**One team per repo, grown per task.** A follow-up, related or not, goes to the live team, never to a second team: D1 picks the playbook for the new task and adds the seats it lacks. A role is reused; its memory only when it helps (D3). Seats the task doesn't use stay idle and cost nothing. Assemble a second team only for separate work the user names as such, and in worktree mode.

## Assemble

### A1. Scope

Read the task or goal, along with any issue or PR it references, and AGENTS.md / CLAUDE.md, the README, the package manifest and a file listing with line counts. When those settle every context signal below, skip the scout and say so in the gate. You may open one source file the task points at. Under `--seats`, spawn no scout or expert lookup: a seat in the file explores. When you would need more, spawn a **scout** instead (`team-reader`, the `light` tier's model and effort, read-only in your checkout, no seat spec) to map the code for you: where the work lives, the patterns already in use, how tests are written and run, and the **context signals** that set model and effort (the codebase's size and familiarity, test strength, risky domains in scope). Ask it for at most 40 lines with file paths, no file contents. After that, read a source file yourself only to settle a specific question the map raises. Answer every question you can from the repo yourself.

Read the user model (proactive, "The user model"). Draft a **brief**: the goal, what done looks like (acceptance criteria the team can check itself), in and out of scope, what to leave alone, the affected areas, the risks (security, data, privacy, money, prod, public API), and open questions. When the chosen playbook runs Define (playbooks/patterns.md), leave acceptance criteria out of the brief: Define's `build` rows are the acceptance, written by the seat the playbook names.

Put each open question through the answer ladder (`protocol.md`, Answer ladder) before it can reach the user: the repo, then the experts. When the brief raises product, architecture or end-user questions, spawn the matching expert seats as short lookups (`team-reader`, read-only, the ask format) and ask them in parallel. Sort what is left into proactive's buckets.

Done when every open question that remains is in the user's bucket, and every call you made for the user is listed with how to undo it.

### A2. Shape, size, type

**Forced seats.** `--seats <file>` fixes the team, for an experiment or the user's own setup. The file holds an optional `playbook: <name>` line (`--playbook` overrides it) and one table under exactly this header: `| label | persona | agent type | model | effort | purpose |`. The file is the team: skip sizing, type modifiers, release-risk seats, `research.md` and the playbook's Seats table, and spawn no seat it doesn't list. Read the named playbook (or the one Choosing a shape picks) for its Communication table and review gates only. Copy each row into `roster.md` with its model and effort as written, `base` set to `forced` and `signals` to `-`, and add `forced: <file>` and `playbook: <name>` lines under `autonomy:`. Every listed seat runs on every task, however small the job looks, and you write no feature code yourself. Skip A3: the gate shows `size: forced` and the file's seats. Proactive's stop conditions still apply.

**Release risk comes first.** A task that writes a migration, deploys, or changes production config runs **builder-critic** with the release engineer as critic, at any size, even one file: a builder seat writes it and the critic reviews it, and you write none of it yourself. Chain it after any other shape that also matches.

Run `sed -n '1,/^## Rules every/p'` on [`references/playbooks/index.md`](references/playbooks/index.md) every time, even when the job looks small or obvious, and pick the playbook by the job's **shape**, using its "Choosing a shape" questions. Read only the chosen playbook's file, plus the next one if you chain. Each playbook file gives its Seats table (count per size, default tier) and its Communication table (every path the team may use). Run the team exactly to those tables: seat every row with a count at the chosen size, even one whose job you think you could do yourself. For `/team assemble` with no single task, read no playbook file: staff a developer plus the seats the type modifiers imply, name the playbook each kind of request will use, and read a playbook's file at the first dispatch that uses it.

Size the work, which sets headcount and gates within the playbook:

| Size | Signals |
|---|---|
| **S** | One area, a few files, no design decision, no risk dimension, cheap to redo. |
| **M** | One feature area across several files, or one risk dimension (auth, data shape, performance). |
| **L** | Several modules or surfaces, product decisions to make, or high stakes. |

An underspecified ask (playbooks index, question 6) is at least M: its product decisions exist even before anyone has named them.

When a case is borderline, size up when there is risk and size down when the change is cheap to redo. Tag the type (`ui`, `copy`, `backend`, `data`, `security`, `infra`, `bug`, `refactor`, pricing/billing) and apply the type modifiers from the index. Pick personas by their "Seat when" line alone (see Finding a persona). Each seat reads its own persona file, from the path in its seat spec; leave the bodies unread. When you're unsure whether more agents will help, read [`references/research.md`](references/research.md) and choose the smaller team. The size never overrides the playbook: once Choosing a shape has picked one, size within its table.

**Finding a persona.** Look in this order and take the first match: `<repo>/.agents/team/personas/`, `<repo>/.agents/local/personas/`, `~/.agents/team/personas/`, this skill's [`references/personas/index.md`](references/personas/index.md), then the team's own `.team/<slug>/personas/`. Outside the shipped index, match on each file's `Seat when` line (`grep -H '^\*\*Seat when' <dir>/*.md`).

**A new persona.** When the job needs expertise none of them covers (a payments-compliance expert, a game-balance designer), write one into `.team/<slug>/personas/<name>.md` with the five fields of the personas index (Seat when, Lens, Owns, Delivers, Load) and mark its gate row "new persona". After its first job that the user found useful, offer once to save it: "Save `<name>` for next time? Every project (`~/.agents/team/personas/`), this repo (`.agents/team/personas/`, committed), or no." A persona built from one real person's words (a stakeholder twin) is personal data: offer only every project or `.agents/local/personas/` (kept out of commits), never a committed path.

Done when you have a playbook (or chain) whose file you have read, the number of the "Choosing a shape" question that matched, a size, type tags, the seats with their Communication rows and any named pairs, and, for parallel work, workstreams or shards with file ownership.

### A3. Agent type, model, effort

For each seat:

1. **Agent type**: `team-builder` for a seat that writes code, `team-reader` for every other seat. The persona lives in the seat spec, not the agent type. The end user spawns as `team-end-user`.
2. **Signals**: take the seat's base tier from the playbook's Seats table. Check every signal in the index's "Model and effort" section against the seat's own slice, using what you saw in A1, and list the ids that apply (or none).
3. **Model and effort**: run `python3 <skill dir>/scripts/tier.py <base> <ids> --persona <persona> --seat <label>` once per seat, in one shell call for the team, and use the tier, model and effort it prints. Never pick them by hand. Pass model and effort explicitly on every spawn (this skill is the instruction that authorizes setting `effort`), so what the gate shows is what runs.

Done when every seat has an agent type, a base tier, its signal ids, and the model and effort `tier.py` printed for them.

### A4. Team gate

Send the user one message:

- **Plan**: the playbook file (for example `proposal.md`, matched by Choosing a shape question 1) and why the shape fits, size, type, and the deliverable (a PR per build task, or a written finding).
- **Team** table, one row per seat:

  Every persona is a name from the personas index table, and every seat label comes from the playbook's Seats table.

  | Seat | Persona → agent type | Model | Effort | Works in | Purpose | Why this tier |
  |---|---|---|---|---|---|---|
  | `dev-api` | developer → `team-builder` | sonnet | medium | your checkout, on the task branch | builds the invite API | playbook default |
  | `security` | security → `team-reader` | sonnet | xhigh | read-only (your checkout) | reviews token handling | `deep +U2 → deep, xhigh`: auth code has no tests |

- **Cost**: the seat count, how many run at once, and the models (for example "2 sonnet seats and 1 haiku scout, 2 at once").
- **Workspace**: "in place" (code seats work in your checkout, on the task's branch, one writer at a time; the checkout must be clean and left alone while a task runs) or "worktrees" with the reason (`--worktree`, or a playbook with parallel writers).
- **Autonomy**: the level and where it came from (flag, config).
- **Decided for you**: the calls you made from A1, one line each with how to undo. Omit when empty.
- **Questions**: only those in the user's bucket, at most four, numbered, each with your recommended answer, so the user can reply "yes to all". Use the multiple-choice question tool when the client has one. When there is no user model yet, add one optional question: "Answer five quick questions so the team can predict your calls (or seed it from past team decisions)?" and, on yes, build it from proactive's template.
- Close with "Starting now." Under `--plan`, close with "Create this team and go?" and wait; apply any edits in the reply, such as a changed model or effort. Edits at this gate are free, because no seat has spawned yet. `/team assemble` closes with "Creating the team."

Done when the gate is printed, and under `--plan`, approved.

### A5. Set up

1. Write the **team folder**, `.team/<slug>/`, for every team, including one assembled for a single question, and add `.team/` to `.git/info/exclude`:
   - `brief.md`: the approved brief plus a **Decisions** log. Only you edit it.
   - `contracts.md` (M and L): every interface that crosses a seat boundary, and file ownership. Only you edit it.
   - `seats/<label>.md`: each seat's **seat spec** (template in [`references/protocol.md`](references/protocol.md)). You spawn the seat from it, in this session or a later one.
   - `log.md`: the team's timeline, one timed line per event (format in `protocol.md`, Log). Only you write events; peers append their message lines.
   - `backlog.md`: found work, one line each with an id (`F<n>`), where it was found, and status (`queued`, `taken: TASK <n>`, `dropped: <why>`). Kept across tasks; seats report found work and you add it.
   - `roster.md`: `status: live`, `autonomy: <level>`, then one row per seat under exactly this header, 12 cells per row (`status.py` warns on any other count):
     `| label | persona | agent type | base | signals | model | effort | spec | agent id | worktree | status | jobs done |`
     `base` is the seat's base tier and `signals` its ids from A3, space-separated, or `-` for none; `status.py` recomputes the model and effort from them and flags a mismatch. Under `--seats`, `base` is `forced` and `signals` is `-`.
     The agent id stays empty until spawned; `worktree` holds the path and branch in one cell, empty in place.
2. In worktree mode only, create each code seat's **standing worktree** as the index defines it, install its dependencies the way the repo does (for example `npm ci`), and record the path and branch in `roster.md`. Worktrees are separate checkouts without `.team/`, so every spec and message gives **absolute paths** into your checkout.

Spawn **lazily**: a seat is spawned on the first dispatch that uses it. For `/team <task>`, go straight to Dispatch.

Done when the team folder and the seat specs exist, plus the worktrees in worktree mode. For `/team assemble`, report the roster in one short message and stop.

## Dispatch (a task)

### D1. Route

Pick the playbook for this task: release risk first (A2), then the index's "Choosing a shape", which you run for every task, and read the playbook's file if you haven't this session; it may differ from the one the team was assembled under. Add the task's section and acceptance criteria to `brief.md` (or, when the playbook runs Define, leave the criteria to it). If it needs a seat the team lacks, or a higher tier, that seat gets a gate row. Otherwise print the build gate. The first task of `/team <task>` skips it, since the team gate covered it. Log the task's `plan` line (job `TASK <n>`, note: the task in a few words, then `· playbook <name> · Q<n> · size <S|M|L>`, plus `· routed <name>` when the matched playbook was off and a simpler one ran (playbooks index, Enabled playbooks), the shape question that matched, `forced` for Q under `--seats` or `--playbook`); it starts the task's clock in `/team status`, and the manifest records the playbook, question and size from it.

Map the code as A1 does: one source file yourself at most, a scout for more.

Done when the gate is printed (approved, under `--plan`), you know which seats it uses, and `log.md` holds the task's `plan` line.

### D2. Branch

For a code task, create a fresh feature branch for it per proactive's commit and PR behaviour. Each task gets its own branch and its own PR, except a fix the user asks for while reviewing a branch: that goes on the branch they are reviewing.

- **In place**: check `git status --porcelain` is empty (`.team/` is excluded), else stop and ask the user. Cut the task's branch from the base branch, never from the current HEAD (`git switch -c <branch> <base>`), so it carries no earlier task's commits. Code seats commit to it directly, one writer at a time.
- **Worktrees**: each code seat's task message tells it to reset its worktree branch to the task's branch first. Send that only once D4 of its previous task has merged or discarded all of its work.

### D3. Run

Send each seat the **task message** from `protocol.md`. For each seat, choose **resume or fresh**:

- **Resume** (`SendMessage` to its agent id) when the id is live, meaning you spawned or resumed it in this session, and the seat's earlier jobs bear on this one: the same code, feature or line of work.
- **Fresh** (spawn from its seat spec) when the earlier jobs are unrelated, when the job needs an unbiased view (an end user or critic judging work it watched being built), when its `jobs done` reaches about 5, or when its id is not live. Give a fresh seat a 3-line summary of any earlier work it needs.

To spawn, append the task message to the seat spec and pass the roster's `model` and `effort`. In the same command as each spawn or `SendMessage`, log the seat's `start` through `scripts/log.py` (protocol.md, Log); on a spawn, that command also writes the new id into the seat's `roster.md` row and sets its `jobs done` to 0. Log `done`, `question` or `blocked` when its report arrives. Run every seat the gate showed. An approved gate binds: drop a seat only when its work turns out not to exist, and name it in the report. Under `--seats`, drop none. A job that looks small enough to do yourself is no reason; the user approved the seats. Run seats in parallel when the playbook allows; in place, a writer never runs beside another writer.

Work the **inbox** with the answer ladder in `protocol.md`; seats ask mid-run and consult each other directly (`protocol.md`, Consults), so most questions never reach you. Log every answer that changes scope or a contract under Decisions, and tell every seat a contract change affects. Escalate to the user only on a stop condition or a question in the user's bucket (`protocol.md`, Escalating to the user).

Done when every seat used has reported `DONE`, each result meets its acceptance criteria, and `log.md` holds a `start` and a `done` line for every spawn, so each seat's `roster.md` row carries its agent id.

### D4. Integrate and verify

For tasks whose deliverable is a written finding, skip to D5 and report the synthesis.

1. In worktree mode, merge each seat's worktree branch into the task's feature branch, one workstream at a time. Resolve conflicts yourself, using `contracts.md` to decide who was right. In place, the seats' commits are already on it.
2. Run lint, typecheck, build and tests, and fix what integration broke.
3. Run the playbook's review gates, Sign-off included when the playbook has it. Send each finding to the seat that owns the file, or fix it yourself when the fix is small.

Done when validation is green, every finding is fixed or rejected with a reason, and any Sign-off is done.

### D5. Ship and report

1. Commit, push and open the task's one PR, holding the brief, the playbook and seats, the decisions, the validation evidence and the follow-ups. Never merge.
2. In one command: increment `jobs done` in each used seat's `roster.md` row, check every spawned seat's agent id is there, and, in place, switch your checkout back to the branch the user started on.
3. Add the task's found work to `backlog.md`. Write the report in the shape of proactive's final report (Done, Verified, Decisions, Needs your eyes, Found work, with backlog ids), plus the playbook's **Signed off** line when it ran Sign-off, plus **Team**: one line per seat used, and **Questions answered for you**: the count, plus the ones worth knowing. Offer to save any new persona that proved useful (A2).
4. **Status view**: run `python3 <this skill's dir>/scripts/status.py .team/<slug> --record <slug>-<n> --manifest` for every task, chained ones included, and copy its output whole into a code block after the report: every line, bars included, exactly as printed. The user reads the chart itself. Only when that output has a line starting `unused in the last 10 jobs:`, add one line offering to drop the seats it names. `--record` adds the task's cost to proactive's spend ledger and prints today's total on its `spend:` line. `--manifest` writes `.team/<slug>/manifest.json`: the seats that actually spawned, their models, tokens and cost, and whether you read proactive in full.
5. The team stays live. End with proactive's single closing question, except at `high`: while `backlog.md` has a `queued` item, the `spend:` line's total is under the day cap, and no proactive stop applies, end the report with "Starting F<n> next: <one line>. Say stop to halt.", mark it `taken: TASK <n+1>`, and go straight to D1 for it in the same turn: the message that says "Starting F<n>" also carries the tool calls that start it, since a message with no tool call ends your turn and stalls the queue; report each task as it ships. Only an empty queue, the day cap or a proactive stop ends the chain: "a good point for you to look" is none of them. A queued item that touches auth, money or personal data still runs, with its required consult; one that hits a stop condition is skipped with one line and the next item taken.

Done when your final message holds the report, with its **Signed off** line when Sign-off ran and its **Team** line, `status.py`'s output copied whole in a code block, and the closing question. At `high`, done only when `backlog.md` has no `queued` item or a stop applies.

## Ask (a question)

1. Pick the seats whose lens bears on the question, or every seat when the user says "ask the team". Route it even when you could answer it yourself: the user asked for the team's view.
2. Send each seat the **ask message** from `protocol.md`, in parallel and independent: no seat sees another's answer. Spawn any seat without a live agent id from its spec. Log a `plan` line for the ask, a `start` per seat, then a `done` per seat as each report arrives (job `ASK <n>`).
3. Relay in the format in `protocol.md`: each seat's answer, attributed, then your synthesis, then any disagreement and your call on it. End with the status view (D5).

Done when the user has one answer that carries every consulted seat's view.

## Reshape

`add`, `drop` and `swap` change the roster; an added or up-tiered seat gets a gate row (Autonomy and stops). Dropping a seat removes its roster row and spec; a later task re-adds it from the persona if needed. Before a dropped seat's worktree (if any) is removed, its unmerged work is merged or the user agrees to discard it. Update `roster.md` and the seat specs.

## Disband

Merge or discard (asking the user) any unmerged seat work, remove every standing worktree and its branch (worktree mode), move `.team/<slug>/` out of the repo with `mv .team/<slug> "${TMPDIR:-/tmp}/team-<slug>-$(date +%s)"` (recoverable until the OS clears it), and confirm in one line with that path. Disband is the only cleanup: finishing a task leaves the team live.
