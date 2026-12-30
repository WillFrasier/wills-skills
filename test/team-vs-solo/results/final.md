# Final batch: team vs solo (book-reviews, n = 8 per arm)

Pre-registered in PLAN.md §12 on 2026-12-19, before any batch run. Raw numbers: `final.json`, `final-metrics.md`, `final-flakiness.json`. Analysis script: `analyze_final.py`.

## Verdict

**No measurable benefit from the team, and it costs about 29% more (+$0.14 per task, p = 0.003).**

- **Cost:** T cost about $0.14 more per task than S, roughly 29% ($0.62 vs $0.48, p = 0.003).
- **User minutes:** no detectable difference (15.25 vs 15.10, p = 0.67; 95% CI of the median difference −0.65 to +1.10 minutes).
- **First-try score:** no detectable difference (14.9 vs 14.8 of 22, p = 1.0).

The pre-registered label is **"Team hurts"**, but only under the significance reading of "no gain". The point-estimate reading gives "No detectable difference". The analysis script first printed "No detectable difference" and was changed to "Team hurts" after the dry run; see the next section. The label rests on cost alone. On minutes, the team does no harm.

### How "no gain" was read (decided after the dry run)

§12 says "Team hurts" if T "costs more with no gain in quality or minutes". It doesn't say whether "gain" means any point estimate in T's favour or a significant one.

| Reading of "no gain" | T's first-try score is +0.12 checks (p = 1.0) | Verdict |
|---|---|---|
| Point estimate: any positive difference is a gain | counts as a gain | No detectable difference at n = 8 |
| Significance: a gain needs p < 0.05, like the "helps" clause | not a gain | **Team hurts** (costs more) |

- **What I used:** the significance reading. It is symmetric with the "helps" clause, which needs p < 0.05, and a +0.12-check difference at p = 1.0 is noise.
- **When it was decided:** after a dry run on 22 of the 24 runs had shown the first reading's result. The first version of the script used the point-estimate reading. Count this as a post-hoc decision.
- **Caveat:** at n = 8, the significance reading makes "hurts" the default label for any arm that costs more, because the test has too little power to show a gain.
- **What holds under either reading:** T costs significantly more, with no measurable benefit on this task.

## Results (intention to treat: all 8 runs per arm)

| Metric | S solo | R self-review | T team | T − S (p, 95% CI of median diff) | T − R (p, 95% CI) |
|---|---|---|---|---|---|
| **User minutes to done (primary)** | 15.10 | 17.39 | 15.25 | +0.15 (p = 0.67, −0.65 to +1.10) | −2.14 (p = 0.43, −1.15 to +0.70); the whole gap is R8 (31.9 min) |
| First-try score /22 | 14.75 | 14.62 | 14.88 | +0.12 (p = 1.0) | +0.25 (p = 0.57) |
| Feedback rounds | 4.00 | 4.62 | 4.00 | 0 | −0.62 (p = 1.0) |
| Done within 10 rounds | 8/8 | 7/8 | 8/8 | – | – |
| Cost (USD) | 0.48 | 0.57 | 0.62 | **+0.14 (p = 0.003, +0.04 to +0.24)** | +0.05 (p = 0.34) |
| Agent wall time (min) | 2.05 | 3.14 | 2.44 | +0.39 (p = 0.040, −0.04 to +0.80) | −0.70 (p = 0.22) |
| Out-of-scope fixes | 1.12 | 1.00 | 0.50 | −0.62 (p = 0.18) | −0.50 (p = 0.19) |

- **Test:** exact two-sided permutation on the difference in means.
- **Interval:** bootstrap 95% CI of the median difference, 10,000 resamples, seed 20261219.
- **No correction:** two comparisons, reported as such.
- **Agent wall time:** p = 0.040 is a secondary outcome, and the CI of the median includes 0. Treat it as weak.

**Per protocol, descriptive only:**
- 4 of 8 T runs spawned a helper. Each spawned exactly one `team-builder` seat; there were no reviewer or QA seats.
- Those 4 runs averaged 15.4 user minutes, the same as all of T.
- The extra cost sits in those runs: $0.70 for the 4 helper runs and $0.54 for the 4 without, against $0.48 for S.
- The team skill loaded in all 8 T runs, so the manipulation took place. In practice, "team" on this task meant at most one delegated builder.

## What this result does and doesn't show

**1. On this harness the primary outcome barely varies.**
- 23 of the 24 runs had exactly 4 feedback rounds. The R8 rerun had 9.
- Minutes hardly vary: S ranged from 14.5 to 16.5 and T from 14.7 to 16.1, with a pooled SD of about 0.63. At n = 8 per arm, the smallest difference this design could reliably detect (80% power, α = 0.05) is about 0.9 minutes, roughly 6%. A larger effect would very likely have shown up.
- 18 of the 24 runs followed the same score curve, 15 → 17 → 19 → 21 → 22, with the simulated user naming 2 problems a round. In every round of every run, the agent fixed only the problems it was told about, with one exception: in T7, one round gained 3 checks after 2 complaints.
- So feedback rounds are set by first-try failures. Minutes differ only by how long the agent's summaries are.
- "No difference in minutes" means the scripted fix loop puts every arm through the same steps. It doesn't show that team and solo cause the same cognitive load in real use.

**2. Proactivity is at the floor in all three arms.**
- Before being told, the agents found almost none of the roughly 7 missing preference or integration items. The only unasked fix was the one in T7. This held in every arm, including the team with its helper.
- That is the behaviour the team skill aims to change, and on this task it didn't.
- **Correction (2026-12-20):** the `proactive` skill was not active, so this section says nothing about proactive. S and R never invoke it, by design. In T only T8 read it, and only its first 40 lines, because team 2.0.0 required it only "while a team is live". Fixed in team 2.0.1, and tested on its own as arm P.

**3. One task and one model.** The result is for Sonnet on book-reviews. It doesn't generalise to larger tasks, where parallel seats might pay off.

## Data quality

- **Isolation:**
  - 0 runs loaded the global CLAUDE.md.
  - 0 advisor calls.
  - 0 answer-key leak hits.
  - 0 file accesses outside the run folder.
  - 0 agent errors.
- **Harness hash:** all 24 counted runs match `b6ef69c2399b`.
- **Invalid runs, per §12:**
  - R3 and R8 ended in `harness_error`: the scorer failed on one round.
  - Both were moved to `runs/_invalid/` and rerun once, after the batch had finished, so they ran out of block order.
  - Rescoring their saved final commits by hand gave a stable 0.955 for R3. R8 gave 0.682 once and 0.727 once.
- **R8 rerun:**
  - It reached 21/22 by round 6 and then stalled on P6 ("a review needs written text") for 5 more rounds.
  - The agent repeatedly said the rule was in place: the server rejects text under 10 characters with a 400.
  - The check failed with the assertion `review with no text was stored`, which fires when the name "Ada" appears on the book page.
  - I didn't pin down whether this is an agent bug or a false negative in the check. Per §12 the run stands and counts at the 10-round cap. It may be a false negative in the check, which would inflate the R arm's minutes and cost.
  - R8 is in the R arm, so it affects only T vs R and has no effect on the T vs S verdict.
- **Scorer stability:**
  - Each of the 24 final commits was rescored 3 times. No check changed between those 3 rescores.
  - In `final-flakiness.json`, T5 and T7 show 0 because the script scored the default branch. Rescored separately on their `feature/book-reviews` branch, each gave the same result all 3 times.
  - Scorer noise isn't zero, though. 2 of the 24 final commits had a failed check in the score recorded during the run that passed on all 3 rescores: T4 on I3 and S6 on I4. The invalid R8 commit also flipped, on P3.
  - No counted round had a harness failure partway through a run.
- **Spend:** $14.16 of agent spend for the batch, including the 2 invalid runs and their reruns, against a $30 cap.

## Bottom line for the skill

On a medium feature with a scripted "60–70% then fix the rest" user, `/team --go` acts like solo Claude with roughly 30% more spend. It spawns at most one builder, finds no more problems on its own, and saves no user time.

If the team skill is meant to cut user effort, it has to show up as more of the unasked items found on the first try. This task can measure that, and it didn't happen. The next change worth testing is to the skill: for example, a mandatory reviewer or end-user seat that checks unstated preferences before the first hand-off. More runs of the current version won't change this result.
