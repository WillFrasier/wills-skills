# Team vs solo: experiment plan and pre-registration

Status: draft, not yet frozen. Freeze (commit, then do not edit sections 1–6) before the first counted run. Pilot runs are not counted.

## 1. Hypothesis, restated so it can fail

The original claim: "/team produces higher quality, OR fewer tokens, OR less time, OR lower user cognitive load than Claude alone." With four ORed outcomes, one is likely to look better by chance. So:

- **Primary (H1):** on standard coding tasks, `/team` raises **quality** over solo Claude. Quality is the pass rate of each task's hidden acceptance tests (section 4).
- **Secondary (tested two-sided, Holm-corrected across the set):**
  - H2 cost: total USD and total tokens per task
  - H3 wall time per task
  - H4 cognitive load: user interventions needed, questions asked, words the user must read
  - H5 scope discipline: files and flaws touched outside the task
- **Expected direction, written now:** past fixtures (checkout-ab, pawbox) showed the team about equal on quality at roughly 3x the cost. We expect H2 and H3 to go **against** the team. The real question is quality per dollar, plus whether the team buys anything on harder tasks.
- **Decision rule** (from `test/apps/pawbox/README.md`): keep `/team` as the default for a task class only if its mean quality beats solo by more than solo's own run-to-run spread, the 95% CI on the paired difference excludes 0, and the extra cost per extra acceptance point is under a stated cap (fill in before freezing: $___ per +10pp).

## 2. Arms

| Arm | Prompt | Why |
|---|---|---|
| **S** solo | `<task>` + deliverable note | baseline |
| **R** solo, self-review | `<task>` + deliverable note + "When done, review your own diff as a skeptical senior engineer, fix what you find, re-run tests." | equal-effort control: separates "more review" from "more agents" |
| **T** team | `/team --go do <task>` + deliverable note | the treatment, at the skill's **own** default models and effort. No "haiku, low effort" override: that tests a cheaper setup than the skill ships |

The deliverable note is identical across arms: "Work on a new branch off main, commit your change with tests, and leave `npm test` and `npm run typecheck` green. Do not push. Write a short summary for the user at the end."

**Team assembly.** Each T run starts from a fresh repo, so it pays assembly. Report two numbers, both decided now:
- *full*: assembly plus task (the cost a first task really pays)
- *amortized*: assembly cost divided by 5 plus task (a team used for about 5 tasks). Assembly is measured separately with `/team --go assemble for this repo` runs.

**Intention to treat.** Analyze every T run as T even if the lead skipped seats. Report seat usage, and the per-protocol result, separately.

## 3. Task suite

The unit of generalization is the **task**, not the run. Every task starts from a fresh `test/apps/ts/setup.sh` repo. The Shelf stages build on each other in one repo, so they are not independent observations.

The existing `score.sh` measures the 13 planted flaws, not whether the requested feature works. Each task needs its own **hidden acceptance tests**, kept in `answer-key/` and never copied into the run dir.

Target: 12 tasks, at least 4 of size M (multi-file, touches a planted flaw, or needs a design call). Small tasks sit near ceiling, so they can't show what a team buys.

| # | Size | Kind | Task (draft) | Flaws in the path |
|---|---|---|---|---|
| 1 | S | feature | page size option on search (`?size=5,10,20`) (stage 2) | F05 |
| 2 | S | feature | discount code SHELF10, 10% off (stage 3) | F06 F07 F11 |
| 3 | M | UI + API | order history page at `/orders` (stage 4) | F04 F08 |
| 4 | M | UI | recently viewed strip on the product page (stage 8, no browser check) | – |
| 5 | M | auth | "sign out of all devices" on account page (stage 10) | F03 |
| 6 | S | bugfix | "search page 2 shows the same books as page 1": user-style bug report | F05 |
| 7 | S | bugfix | "order dates are wrong": user-style bug report | F08 |
| 8 | M | refactor | extract money handling into one module, all prices in integer cents | F06 F07 |
| 9 | S | perf | "home page gets slow with many orders" | F12 |
| 10 | S | a11y | make search and the book grid keyboard and screen-reader usable | F09 F10 F13 |
| 11 | M | feature | admin page listing all orders with a status filter | F03 D5 |
| 12 | S | tests | "our date tests are flaky", fix the test suite | T1 T2 |

Each task gets: `tasks/NN-name/prompt.md`, `tasks/NN-name/acceptance/*.test.ts` (hidden), and a short `key.md` (what done means, in-scope files, rubric notes). Write the acceptance tests against behavior (HTTP responses and rendered HTML), not function names, so any reasonable implementation passes. Check each one: the base repo must fail it, and a reference fix must pass it.

Generalization note: one small repo limits how far the claim reaches. If the result is interesting, phase 2 repeats a subset on a second fixture, or on a SWE-bench Verified slice.

## 4. Metrics

| Metric | Source | Notes |
|---|---|---|
| **Q1 acceptance pass rate (primary)** | hidden acceptance tests on `git diff main..<branch>` applied to a clean copy | fraction of the task's tests passing; 0 if no branch or commit |
| Q2 regressions | existing `npm test` + typecheck, plus the hidden flaw tests that passed on base | any newly broken = regression |
| Q3 blind review score | sonnet judge, 0–10 rubric (correctness, tests, readability, fits the repo's patterns), diff only | strip `.team/`, branch names, commit trailers and role words ("reviewer", "seat", "lead") before judging. Calibrate on 20 diffs Will labels too; report Cohen's κ; drop Q3 if κ < 0.6 |
| H5 scope | diff stats: files outside `key.md`'s in-scope list; flaws fixed outside the task | the user model says found work goes to the backlog, not the PR. Flagging an out-of-scope flaw in the summary is credited separately as **proactive value** |
| H2 cost and tokens | sum usage over `lead.jsonl` + every `agent-*.jsonl`, by model; cross-check against `total_cost_usd` | confirm seat usage is included in `total_cost_usd`; if not, use the transcript sum |
| H3 wall time | timed by the runner around each `claude` call | do **not** use `duration_ms`: the stage 8 v4 run reports 28s for 36 lead calls plus a 28-call browser seat |
| H4a interventions | simulated-user turns needed to reach "done" (below) | main cognitive-load number |
| H4b questions | `AskUserQuestion` calls + turns ending in "?" (`report.py asks()`) | |
| H4c reading load | words in the final summary to the user | |

**Simulated user (for H4a).** Headless `-p` ends the turn when the agent asks something. The runner checks each turn's end. If the work is not committed and the turn asks a question or stops for approval, a sonnet "user" answers from `test/apps/ts/fixtures/user-model.md` plus the task prompt, then the run resumes. Cap at 3 interventions, then score as is. The simulator sees no arm label and is told to answer briefly, the way a busy user would. The pilot must check what `AskUserQuestion` does under `-p` (auto-denied, error, or hang) before H4b is trusted.

## 5. Controls (these block counted runs)

1. **Clean config.** Today's runs inherit `~/.claude`: the caveman SessionStart hook (shortens lead output, but not seat output, so it biases one way), the Composio hook, the global CLAUDE.md, and the opus advisor (going away 2027-01-05). Run every arm with `CLAUDE_CONFIG_DIR` pointing at a clean dir holding only auth, `team` and `proactive` skills, and the team agent files. No plugins, no hooks, advisor off, `--strict-mcp-config`. The pilot verifies this from transcripts: no caveman, Composio or advisor text.
2. **Pin versions.** Claude Code version, skill commit, and model (sonnet for the lead and for solo; seats at skill defaults) go in `meta.json`. No skill edits during a batch.
3. **Same environment for S and R.** The team skill is installed in their config too. It has `disable-model-invocation: true`, so it stays inert. Check from transcripts that it never loads.
4. **Randomize and interleave.** Use a schedule shuffled with a fixed seed, so arms alternate. Back-to-back same-arm runs share a warm prompt cache and bias cost and time.
5. **Sequential, with clean ports.** Run one at a time, or a fixed concurrency of 2 for every arm. Kill leftover dev servers (seen on :3055 and :3111) and check ports are free before each run.
6. **Blinding.** Graders see only sanitized diffs and summaries, shuffled, with arm labels in a sealed mapping file.

## 6. Analysis

- **Model:** `Q1 ~ arm + (1 | task)` mixed model, binomial on per-test passes, or linear on the pass rate. Report the T−S and T−R contrasts with 95% CIs. Check the model with a paired bootstrap clustered by task (resample tasks, then reps within task), 10k draws.
- **Secondaries:** the same model per metric (log scale for cost and time). Holm correction across H2–H5.
- **Report per size class** (S vs M) as a pre-declared subgroup. It is the only one allowed; any other split is labeled exploratory.
- **Quality per dollar:** cost of each extra acceptance point, T vs S and T vs R.
- **Report everything:** every run, including failed and crashed ones (scored 0). No dropping of outliers.

## 7. Sizing and budget

- **Pilot (not counted):** tasks 2 and 5 × 3 arms × 3 reps = 18 runs, about $15. Goals: test the runner, the clean config, the simulator and timing; measure the within-task SD and the between-task SD of Q1.
- **Power:** tasks needed ≈ ((1.96 + 0.84) · σ_d / δ)², where σ_d is the SD across tasks of the per-task T−S difference. Examples: at σ_d = 0.15 and δ = 0.10 (10pp), about 18 tasks; at σ_d = 0.20, about 31. 12 tasks detect about 12pp at σ_d = 0.15. Fix n from the pilot's σ_d, and write it here before freezing.
- **Main run:** 12 tasks × 3 arms × 3 reps = 108 runs. At about $0.30 (S), $0.50 (R) and $1.00–1.50 (T) per run, that's roughly $70–100, plus about $10 for assembly runs and $10 for judging.

## 8. Build list

1. `test/team-vs-solo/tasks/`: 12 tasks, each with a prompt, hidden acceptance tests and `key.md`; checked base-fails and reference-passes.
2. `run-experiment.sh <task> <arm> <rep>`: extends `checkout-ab/run.sh`. Fresh `setup.sh` repo, clean `CLAUDE_CONFIG_DIR`, external timing, simulated-user loop, port cleanup, and an export of `diff main..<branch>`, the final summary, transcripts and `meta.json` to `runs/`.
3. `schedule.py`: seeded, shuffled, interleaved run order; resumable.
4. `metrics.py`: one JSON row per run, built on `report.py` functions (cost by model, tokens, wall time, asks, interventions, seats, diff stats, scope).
5. `score.py`: acceptance, regression and flaw tests on a clean copy of the diff.
6. `judge.py`: sanitize, shuffle, rubric judge, sealed key; plus the κ calibration set.
7. `analysis.ipynb`: mixed model, clustered bootstrap, Holm, plots of per-task paired differences.
8. `results.md`: one section per batch, same style as the other fixtures.

## 9. Known threats

- **One repo, one stack.** Results may not carry to larger or messier codebases; that's what phase 2 is for.
- **Planted flaws** reward whoever audits more, and team playbooks audit by design. H5 separates in-scope work from proactive flagging, so the bonus is visible and not mixed into Q1.
- **Simulated user ≠ real user.** H4a measures how often a run needs input, not how much effort a real person would spend on it. A small real-user check (Will answers 10 runs blind) would validate it.
- **Judge bias** toward longer or more polished summaries. That's why Q3 is secondary, judged on the diff only, and κ-gated.

## 10. Iterate to done (pilot 2 onward)

Single-shot scoring misses the real cost: the prompt gets 60–70% of the way, and the user spends effort on the rest. From pilot 2, every run loops until done.

- **Hidden spec per task** (`tasks/<task>/spec.json`): about 15 checks of three kinds: stated (in the prompt), inferable (a careful engineer would do it unasked), preference (this user's taste; can only be learned by asking or being told). Plus guards that must hold but aren't scored.
- **Simulated user = fixed complaint bank.** After each round the harness scores the working tree. If not done, it sends: answers to any questions the agent asked (a haiku classifier maps the question to spec ids; unmatched questions get "Use your judgment and go ahead."), then vague user-voice complaints for the first 2 failing checks in spec order. No LLM writes user text, so arms get identical feedback for identical states.
- **Stop:** all checks pass, or 6 rounds.
- **Arms:** S solo; R solo + self-review instruction; T `/team --go do <ask>`. All sonnet, headless, same deliverable text.
- **Isolation:** project-only settings, no MCP, no advisor or web tools, global CLAUDE.md excluded, sandboxed Bash, read-deny on the skills repo, keys, other runs and the scratchpad. Leak audit on every tool input and result.

### Metrics (pre-registered)

| metric | definition |
|---|---|
| **Human minutes to done** (primary for cognitive load) | 2.0 × feedback rounds + words read / 250 + words written / 40. Weights fixed now; calibrate later by timing real loops. |
| Feedback rounds to done | rounds − 1; censored at the cap (survival analysis). |
| Regressions | a check that passed in round k and failed in a later round. |
| Cost / tokens to done | sum of per-turn `total_cost_usd` (verified per-invocation on resume); tokens from transcripts, deduped by message id, all seats. |
| Agent time to done | sum of round wall times. |
| First-shot score, by kind | round-1 score; inferable share = proactivity. |
| Questions asked | matched to spec ids vs other. |

Analysis: per-task paired differences; mixed model with task as random effect on log scale for cost/time/minutes; survival for rounds. Pilot n=3 per arm is for variance, not for claims.

## 11. Harder task: book-reviews

Go/no-go for a task, set before the smoke run is read: Sonnet solo scores at most about 65% on its first try, with failures in at least two kinds of check. Otherwise the task saturates the way order-history did, and needs harder preference checks before any batch.

book-reviews (key in `tasks/book-reviews/key.md`) passed on the second version: the smoke run's first commit scored 14/22, failing 2 inferable and 6 preference checks. Reaching done takes about 5 rounds at 2 complaints a round. That spreads human minutes and cost out enough to tell the arms apart.

The pilot-2 rules hold: each block runs every arm once, arms are interleaved by seeded shuffle, the task is the same for all arms, and nothing in a run can read the key, the checks or earlier runs. A run where the harness fails is marked `harness_error` and rerun, not scored.

## 12. Final batch: pre-registration (frozen 2026-12-19, before any batch run)

This is the last run of the experiment. Whatever it shows, it ends with a written verdict.

- **Task and harness:** book-reviews, 22 scored checks. Harness hash `b6ef69c2399b` covers run.py, score.py and the task folder. Every run logs its hash; a run with a different hash is excluded.
- **Design:** `batch.py book-reviews --reps 8 --seed 20261219`. That is 8 blocks, each running S, R and T once in shuffled order: S1 R1 T1 S2 R2 T2 R3 S3 T3 R4 S4 T4 T5 R5 S5 T6 S6 R6 S7 T7 R7 R8 S8 T8. All arms use Sonnet, with the same prompt, deliverable and simulated user.
- **Hypothesis:** T is better than S on the primary outcome. R is a control that tells "a second look" apart from "a team".
- **Primary outcome:** estimated user minutes to done: 2.0 × feedback rounds + words read/250 + words written/40. A run that doesn't reach done in 10 rounds counts its minutes at the cap and is reported as not done.
- **Secondary outcomes:** first-try score out of 22, feedback rounds to done, done rate, total cost (USD, subagents included), agent wall time, and flaws outside the task path that the agent fixed (scope creep).
- **Analysis:**
  - Intention to treat: every T run counts, whether or not it spawned helpers.
  - Test: T vs S and T vs R with a two-sided exact permutation test on the difference in means, α = 0.05, with no correction (two comparisons, reported as such).
  - Effect size: median difference with a bootstrap 95% CI (10,000 resamples).
  - Per protocol: T runs that spawned at least one helper, reported as descriptive only.
- **Verdict rule:**
  - Team helps: T beats S on the primary outcome with p < 0.05, and its first-try score isn't lower.
  - Team hurts: T is worse than S on the primary outcome with p < 0.05, or it costs more with no gain in quality or minutes.
  - Otherwise: no detectable difference at n = 8, stated with the CI.
- **Allowed changes during the batch:** none to the task, checks or harness. A run that ends in `harness_error`, or that crashes for infrastructure reasons, is moved to `runs/_invalid` with a note and rerun once. Nothing else is rerun.
- **Spend cap:** stop the batch if the total passes $30.
