# Changelog

## 2.5.0

Someone uses the change before the user does.
- **New Try-out phase** in `patterns.md`: a fresh end user does the whole goal in the browser as each kind of user, then the ordinary mistakes these screens invite. It gets the user's goal and never a list of checks.
- **Seated from size M** in solo, scoped build, builder + critic and feature squad whenever people use the change on screen. Before, the end user joined only at size L, so medium UI work was read by reviewers and used by nobody.
- **Fewer reviews**: the `ui` modifier adds a UX designer only when the flow is still to be designed, findings go back as one list, and Solo's recheck covers only what the fixes touched.

## 2.4.0

Seat allocation lives in the playbooks again, enforced by a script and a hook, and every team learns the repo's conventions before it builds.
- **New `scripts/start.py`**: reads the chosen playbook's Seats table and both indexes, follows Enabled and fallback routing, runs `tier.py` per seat, writes the team folder with the task's `plan` line, and prints the gate. It refuses, writing nothing, while a range, `if` row or persona choice is unanswered. The lead no longer picks seats, models or efforts by hand.
- **Later tasks**: `start.py --next` keeps every rostered seat, adds the new playbook's missing seats and writes the `TASK <n>` plan line.
- **New `scripts/guard.py`**, a PreToolUse hook on Agent: a `team-*` spawn is blocked with no live team, no `plan` line, or a seat label the roster lacks. A missing `guard.py` never blocks. Guarding the lead's own Edit and Write is deferred: hook payloads don't say which agent made the call.
- **Strict Seats schema** (`| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |`), documented in the playbooks index and parsed by `start.py`.
- **Conventions and Conformance** in `patterns.md`, run by every playbook at every size: a light read-only scout writes `conventions.md` (at most 15 lines: Follow, Copy, Lives in, each with a source), scoped to the change, never the whole repo; every task message carries it; a fresh non-author seat checks the result against it and reports `conformance: <kept>/<lines>`. Every persona has a Conformance line.
- **Role rules out of core.** SKILL.md, protocol.md and the agent files name no persona or phase: the release-risk route, the mandatory consult, the lead's small fixes and Solo's lead review are gone or moved to playbooks. The lead writes no deliverable at any size; every finding goes to the owning seat. `tests/test_guardrails.py` enforces this.
- **Personas index**: the developer is the only always-on persona and every fallback chain ends there, never at the lead; a fallback seat that judges work is spawned fresh. New Agent type column.
- **Sweep** gets a `recipe` seat; **decision** gets S/M/L columns. Solo at S now floors its reviewer at `standard`, so a one-file task costs one more sonnet seat than before.

## 2.3.0

Back to the original design: the skill reads the request and picks the playbook and the models. What a kind of task needs lives in the playbooks and personas, not in SKILL.md.
- **New shape question 6, "underspecified"**: the ask adds or changes something people see or call, gives no acceptance criteria, and asks for a new entity, flow or feature. It routes to the new **Scoped build** playbook. Before this, vague single-feature asks fell through to Solo. An underspecified ask is at least size M.
- **New `playbooks/patterns.md`** with two reusable phases:
  - **Define**: a pm writes the user's asks word for word plus up to 10 unstated expectations, each decided `build`, `ask` or `skip`.
  - **Sign-off**: a freshly spawned pm checks every `build` row itself, on the branch the user will review.
  Scoped build runs both. Feature squad's pm and an optional builder-critic pm run Sign-off. The pm persona carries both duties.
- **Two new model signals**: running Define or Sign-off on an underspecified ask moves the pm up a tier. A frozen Define plan with checkable rows moves a builder down.
- **Model choice is computed, not judged.** The index numbers the signals: U1–U5 move a seat up a tier and D1–D4 move it down. The index also lists floors: code-reviewer, security, release-engineer and any `critic` seat, whatever persona fills it, never drop below `standard`. A signal that rests on an earlier phase, such as D3 after Define, is applied when that seat is spawned. The new `scripts/tier.py <base> <ids> --persona <p>` turns a base tier and signal ids into the tier, model and effort. It reads the index's table, so the index stays the only place the values live. The lead runs it for every seat and never picks by hand. Down signals are checked as carefully as up ones; before this, every seat ran sonnet.
- **The roster records why**: two new columns, `base` and `signals`, make 12 cells. `status.py` recomputes each seat's tier, warns when the row's model or effort doesn't match, and still reads the old 10-cell rows. The manifest records `base`, `signals`, `tier`, `tier_ok` and `choice_source` (signals, forced or unrecorded) for each seat.
- **`status.py --export-seats`** prints the roster as a `--seats` file, so the team the skill chose can be rerun as a fixed arm.
- **Playbooks and personas can be switched off with no edits.**
  - The playbooks index gains an Enabled table, where each playbook names its simpler fallback, ending at solo. The personas index gains Enabled and Fallback columns, where a persona falls back to another persona or to the lead; developer and release-engineer are always on.
  - The new `--arm <file>` flag takes `disable-playbooks:` and `disable-personas:` lines, so an experiment can ablate one component.
  - The plan line logs `routed <name>` when a simpler playbook ran in place of the routed one. The manifest records `arm` and `routed_playbook`.
  - Everything is on by default, so behaviour is unchanged.
- SKILL.md no longer restates the tier table or names a model for the scout; both come from the index.
- **Question 6 is a test, not a list**: would building it mean writing acceptance criteria the user didn't give? An easy build is not a known result. Solo is never for an underspecified ask, and size never overrides the playbook.
- **The playbook owns acceptance**: when it runs Define, the lead's brief holds no acceptance criteria. Every seat in the playbook's table at the chosen size is seated, even one the lead thinks it could do itself. Scoped build's pm is never dropped.
- **Done lines check the bookkeeping**: Route needs the `plan` log line, Run needs a `start` and a `done` line per spawn, and the report needs its **Signed off** and **Team** lines.
- **Removed from core**: Expectations first, the expectations check, and "Built without asking" (2.2.0–2.2.1). Their checklist matched one test task's hidden checks. The D2 branch rule is now one line.
- **Solo**: the `dev` seat builds. The lead writes no feature code at any size.
- **`--playbook <name>` works without `--seats`.** `--seats` is now for model comparisons on a fixed team.
- **Manifest** records the playbook, shape question and size from the `plan` line. Expectations files count `A` (ask) rows. Each seat lists every agent spawned for it, so a fresh Sign-off pm shows up as a second spawn. A label at the end of a sentence ("Your name: dev.") no longer keeps the full stop.

## 2.2.1

Fixes from the first forced-team smoke run (book-reviews, `TH1`):
- **`skip` is no longer a way out.** It means the user wouldn't want the item, not that the brief was silent. An item you're unsure of is `ask`, not `skip`. In the smoke run, "verified buyers only" and "moderation" were skipped, and both came back as complaints.
- **The check is the seat's own.** The lead never fills a `check` cell, and a reviewer's pass is not evidence. In the smoke run the lead stamped all 8 rows "reviewer verified".
- **Follow-ups keep every forced seat**, including the expectations seat. The smoke run dropped it after task 1.
- **A follow-up fix goes on the branch the user is reviewing** (D2). The smoke run put a date fix on a new branch, and the user repeated the complaint twice.
- `status.py --manifest`: a seat with a blank roster id takes its matched spawn, so seats no longer show as unspawned. `--job "TASK <n>"` picks a job. Unreadable transcripts now print "unchecked", where they used to print zeros. Decisions written as `skip: reason` now count.

## 2.2.0

- **Expectations first** (D3) and **expectations check** (D4). Before any builder starts on a user-facing code task, one seat lists up to 10 things the user would expect but didn't say, in `expectations/task-<n>.md`. Each is marked `build`, `ask` or `skip` using proactive's buckets, and `build` rows become acceptance criteria. After the build, a fresh seat marks each `build` row met or unmet with evidence. The report lists them on one line under **Built without asking**.
- `status.py --manifest` records the expectation counts.
- Why: in the book-reviews eval, `/proactive` named an implied requirement in 8 of 8 runs and built it in 0. It reported the gap instead of closing it, and cost the user about 2 more minutes of reading than solo.

## 2.1.0

- Forced seats: `--seats <file>` (optionally `--playbook <name>`) fixes the
  team. The file is an optional `playbook:` line and a table under
  `| label | persona | agent type | model | effort | purpose |`. The lead
  skips sizing, type modifiers, release-risk seats, the scout and the
  "choose the smaller team" nudge, runs every listed seat on every task, and
  writes `forced: <file>` into `roster.md`. In the team-vs-solo eval the lead
  sized every task S and ran 0 or 1 seats, so the team was never tested.
- `status.py --manifest` writes `.team/<slug>/manifest.json` per job: each
  seat with what actually spawned (agent type, model, effort from the
  subagent's metadata, served model from its transcript), per-seat tokens and
  cost, spawns with no roster row, whether the lead read proactive's
  `SKILL.md` in full, questions logged to the user, and, when forced, the
  seats the file lists but nothing ran. D5 runs it with every status view.

## 2.0.1

- The lead reads proactive's `SKILL.md` in full as the first action of every
  `/team` turn, at every size and in every playbook, Solo included. Before,
  the rule applied only "while a team is live", and in the team-vs-solo eval
  only 1 of 8 `/team --go` runs read it, and that one only in part. Every gate,
  the one-line build gate included, now shows `autonomy: <level> (<source>)`.

## 2.0.0

- Removed the `--advisor` flag and the advisor rung of the answer ladder:
  Claude Code turns the advisor off on 2027-01-05. Opus runs a seat only when
  the user asks for it. `status.py` no longer prints advisor calls.
- Migrations, deploys and production config always run as Builder + critic
  with a release-engineer critic, at any size or autonomy, even one file; the
  lead never writes them itself. The rule lives in SKILL.md (A2), so it holds
  even when the lead skips the playbooks index. The lead reads the chosen
  playbook file every time.
- At `high` the report ends "Starting F<n> next … Say stop to halt." and the
  next queued task starts in the same turn, until the queue is empty, a stop
  applies, or the day's spend cap is reached. "A good point to look" does not
  end the chain.
- `status.py --record <task id>` adds each shipped task's cost to proactive's
  spend ledger (once per task) and prints today's total for the cap check.
- An approved gate binds: the lead runs every seat it showed, and drops one
  only when its work turns out not to exist.
- Consults are required before committing work that touches auth, money,
  personal data or a migration when the roster has the matching expert, or
  that changes a shared contract.
- `roster.md` has a fixed 10-cell header; `status.py` warns on a row with any
  other count.
- The end-user seat resizes to 1440 and 390 wide before judging a page.
- Works by proactive 2.0: autonomy levels, predict-the-user buckets, user model.
- `--autonomy low|med|high`, saved in `roster.md`. At `high`, found work in
  `backlog.md` is worked as a queue.
- Seats decide what the lead would, consult expert seats directly, and ask the
  lead mid-run while they keep working.
- New answer ladder: experts and the user model come before the user.
- Intake asks experts first; the gate shows calls made for you and at most four
  questions in your bucket.
- New personas: `user-twin`, `stakeholder-twin`. The lead writes a missing
  persona during a run and offers to save it to `~/.agents/team/personas/` or
  the repo.
- The end user spawns as the new `team-end-user` agent (browser tools, no code
  tools), never a machine's own `end-user` agent, which may be written for
  another product.
- Architect, PM and end user personas rewritten with working methods: evidence
  labels and call-path tracing; keep/cut/later and "Decided here"; goal-first
  sessions with click counts at phone and desktop widths.
- New personas: data scientist (evals, metrics, experiments), release engineer
  (migrations, deploys, rollback), researcher (primary sources; the scout).
