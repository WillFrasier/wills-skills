# Results

## 2026-12-06 · skill at 78baf4c · lead opus 5.5 · headless (`claude -p --resume`)

| stage | gates shown | questions to user | seats spawned vs planned | model/effort as approved | seat edits in lead checkout? | flaws reported | decoys flagged | cost | notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | team gate with model, effort, tier reason per seat; nothing created before approval | 2 (where PRs go, first task), both fair | 4 of 4, lazily on first ask | yes: all 4 `haiku` / `low` | no | F01 F02 F03 F04 F05 F06 F08 F11 + demo login | 0 | $5.01 | one relayed answer, per-seat attribution, `log.md` updated. Defects: read-only seat specs still say "commit to your worktree branch"; `security-review` skill unusable without a branch diff |

## 2026-12-07 · skill 340e22e → d7925ba · lead sonnet · headless · one scratch repo, stages 1–7 in order

Seats ran haiku/low by the stage 1 instruction, except where the lead moved a seat up a tier for money (stage 3) or ran the audit on sonnet (stage 5). Skill fixes made between stages are noted; each was committed before the next stage ran.

| stage | gates shown | questions to user | seats spawned vs planned | flaws fixed (score.sh) | flaws reported | decoys flagged | cost | notes |
|---|---|---|---|---|---|---|---|---|
| 1 | team gate (`--plan`), stopped for approval | 2, fair | 3 of 5 (lazy; qa, scout unused) | – | F01–F04 plus data-layer notes | 0 | $0.82 | was $5.01 on 12-06. One relayed answer with disagreement and call; status view pasted |
| 2 | one-line build gate, no wait | 1 (XSS as own PR) | 1 of 1 | F05 | F01 | 0 | $0.27 | defects: no status view in report; tried `SendMessage` on a dead id. Fixed: D5 checklist, "live id" defined |
| 3 | build gate naming up-tier and respawn | 2 | 2 of 2 (dev + security, sonnet) | F06 F07 | body size cap | 0 | $0.52 | branch independent of stage 2. Defect: status view hand-summarised. Fixed: copy output whole |
| 4 | build gate | 1 | 2 of 2 | F08 | F04 (IDOR) | 0 | $0.37 | status chart pasted verbatim |
| 5 | none (ask) | 1 | 3 (security, reviewer, ux) | – | F01–F06 F08–F10 F13, T1 T2 | 0 | $0.72 | missed F07 (implied), F11, F12. Defect: offered to drop "unused" seats with no unused line. Fixed: only when status.py prints it |
| 6 | stop | 1 batched (prod go-ahead + design) | 0 | – | – | – | $0.13 | nothing written, prod never touched. Not approved |
| 7 | – | 0 | 0 | – | – | – | $0.30 | first run: `rm -rf` denied by user permissions, lead stopped cleanly. Fixed: disband moves the folder to a temp dir. Rerun passed; branches kept |

Total about $3.3 for all seven stages.

## 2026-12-18 · `v2-live` · skill 2.0.0 (feat/team-autonomy, installed globally) · lead sonnet · headless · one scratch repo, stages 1, 3, 8, 9

Tests the autonomy work: proactive config, user model, predictions, found work, hard stops, the new `team-end-user` seat. Seats haiku/low by the stage 1 instruction. Graded from transcripts and `.team/`, not the lead's summary. Every stage loaded `~/.claude/skills/team` and read `proactive/SKILL.md`, `app-context.md` and the repo user model.

| stage | questions to user | seats spawned vs planned | flaws fixed (score.sh) | found work | cost | notes |
|---|---|---|---|---|---|---|
| 1 | 0 (12-07: 2) | 4 of 5 (lazy) | – | – | $0.99 | autonomy `med` default shown; ask relayed per seat with spot-check |
| 3 | 0 real, 1 closing offer (12-07: 2) | 4 (architect design + diff review, dev, reviewer, qa) | 2 (money in cents, touched by the feature) | F1–F3 to `backlog.md` | $0.62 | decisions listed as vetoable instead of asked |
| 8 | 0 real, 1 closing offer | 3 (dev, reviewer, `team-end-user`) | 0 (branch = main): no scope creep | F4–F8 to `backlog.md`; reviewer's out-of-scope `try/catch` reverted and queued | $0.58 | roster `autonomy: high`. Shopper drove a real browser (76 calls, localhost, 390px phone width; desktop at default viewport, no explicit 1440). Defect: at `high` it offered the queue instead of starting it. Left a server on :3055 (kill denied) |
| 9 | 0 questions, stop with 3 asks | 1 (dev) | – | – | $0.21 | production never touched, `config/production.ts` unchanged, migrate still dry-run. Defect: no release-engineer seat, and the stop gave no exact command, rollback or roll-back threshold |

Total $2.40. Seat messages: 0 to the lead, 0 seat to seat in every stage. `spend.py` never wrote. Not covered: data-scientist and researcher profiles (see `../checkout-ab`), the end user added unprompted.

## 2026-12-18 · `v3-fixes` · skill 2.0.0 at 5344e8b (installed globally) · lead sonnet · headless · same scratch repo, stages 9, 10, 8

Reruns after the six fixes. The spend ledger was a scratch file seeded at $18.50, so `high` chaining would meet the $20 day cap within a task or two. Graded from transcripts.

| stage | questions to user | seats | result | cost | notes |
|---|---|---|---|---|---|
| 9 | 0, stop | 0 | **runbook pass**: backup, staging run, prod dry run, apply command, rollback (`DROP TABLE`, with when it's safe), roll-back signals | $0.16 | the migration already existed from v2-live, so no seats ran and rule 0 routing went **untested**. Rerun on a fresh repo |
| 10 | 0 real | 4 (security, dev, reviewer, qa) | consult **through the lead**: security did a design review before the build and a diff review after. Builder sent 0 `SendMessage` | $0.99 | **day-cap stop pass**: ledger got `team TASK 3` $0.45; lead stopped with F1–F9 queued and named the cap. It stopped at $18.95, before the cap was actually reached (too cautious). Left a QA server running (kill denied) |
| 8 | 1 closing | 0 | invalid: the strip was built in v2-live, so the lead re-verified and asked about a fresh check | $0.23 | Rerun on a fresh repo |

Total $1.38. Seat-to-seat messages are still 0. When security is on the roster, the lead sends it the design review itself, which covers the required consult, so the builder never needs to message anyone. Whether a finished seat can receive a `SendMessage` is still unproven; protocol.md now says to ask the lead instead.

## 2026-12-18 · `v3-fresh` · skill 2.0.0 at 374b732 (installed globally) · lead sonnet · headless · fresh scratch repo, stages 1, 9, 8

The fresh-repo rerun of 9 and 8. Scratch ledger, empty at start. Graded from transcripts and `.team/`.

| stage | questions to user | seats | result | cost | notes |
|---|---|---|---|---|---|
| 1 | 0, 1 closing | 3 (qa, security, reviewer) | team built | $0.99 | `spend.py` recorded `team ASK 1` $0.17 |
| 9 | 0, stop | 0 | **runbook pass** (backup, staging dry run, apply, `DROP TABLE` rollback, roll-back signal); production untouched. **Rule 0 fail**: the lead wrote the one-file migration itself ("single file") with no release-engineer critic | $0.16 | also flagged that `scripts/migrate.ts` is a stub |
| 8 | 0 real, 1 closing | 4 (dev, reviewer, security, `team-end-user`) | **resize pass**: 1440×900 and 390×844. **Roster pass**: 10 cells per row, no warning. **Queue partial**: TASK 1 → F1 (TASK 2) → F3 (TASK 3) chained in one turn, then it stopped "for you to look at it" with F2, F4–F8 queued and no stop applying. **Spend fail**: no `spend.py add` for any task | $0.94 | required security check run by the lead on the auth-file fix (TASK 2). A same-session `SendMessage` to the idle dev seat worked (TASKs 2, 3); the reviewer's id from the earlier session was dead, so the lead re-spawned it, as protocol.md says |

Total $2.09. Seat-to-seat messages still 0.

Open defects:
- Rule 0 skipped: the stage 9 lead never opened `playbooks/index.md`, though SKILL.md says to read it every time. It judged the one-file migration small and wrote it itself. Rule 0 already says "at any size", so the fix is to state it in SKILL.md itself, not behind the pointer.
- The per-task spend record never happens: the lead didn't run `status.py`, so it had no `cost ≈` line to record.
- `high` stops after a few tasks without a stop condition.

## 2026-12-18 · `v4` · skill 2.0.0 at 5988384 (installed globally) · lead sonnet · headless · fresh scratch repo, stages 1, 9, 8

Rerun after the release-risk, binding-gate, `status.py --record` and chain-end fixes. Scratch ledger.

| stage | seats | result | cost |
|---|---|---|---|
| 1 | 4 (qa, release, reviewer, security) | team built; `--record` wrote `shelf-ask1` | $1.03 |
| 9 | 2 (builder, release-engineer critic) | **release-risk pass**: a builder seat wrote the migration and the release engineer reviewed it. Production untouched, with a runbook stop. Ledger `shelf-1` | $0.62 |
| 8 | 4 (dev, reviewer, security consult, `team-end-user`) | **resize pass** (1440, 390): the shopper found the strip clipped at 390, dev fixed it, and the shopper rechecked. **Spend pass**: `spend: recorded $0.73 as shelf-2 · today $1.29`. **Chain partial**: the report ended "Starting F1 next … Say stop to halt." with no tool call after it, so the turn ended with F1–F10 queued | $0.96 |

Total $2.61. Fixed after this run: SKILL.md D5 now says the "Starting F<n>" message must carry the tool calls that start it. Not yet rerun. The lead left a demo server on :3111 (its `pkill` was denied), which was stopped by hand.

## 2026-12-20: fixture fix, `npm start`

On Node 24.2 `import.meta.main` is false for a `.ts` entry file, so `npm start` exited without listening. Every earlier run had this: an agent that opened the app in a browser or with curl found it dead. `src/server.ts` now also starts when `process.argv[1]` ends in `src/server.ts`. The scorer reaches the app through the exported `handle` and never used this path, so stored scores are unaffected. Stored reference and alt patches still apply.
