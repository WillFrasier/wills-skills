# Pilot 2: iterate to done, order history, 3 arms × 3 reps

Date: 2026-12-19. All arms ran sonnet, headless, isolated. Schedule (seed 20261219): S1 R1 T1 S2 R2 T2 R3 S3 T3. Raw rows: `pilot2.json`.

**Verdict:** the harness works, but this task can't separate the arms. Every run scored 12–13 of 14 on the first try and finished after one round of feedback. Pilot n is for checking variance, not for claims.

## Summary (median, min–max)

| | Solo | Solo + self-review | /team |
|---|---|---|---|
| Finished (all 16 checks) | 3/3 | 3/3 | 3/3 |
| First-try score (of 14) | 12 (all three) | **13** (all three) | 12 (all three) |
| Stated / inferable / preference | 4/4 · 5/7 · 3/3 | 4/4 · 6/7 · 3/3 | 4/4 · 5/7 · 3/3 |
| Feedback rounds to done | 1 | 1 | 1 |
| Complaints sent | 2 | 1 | 1 (1–2) |
| Est. user minutes | 4.4 (4.3–4.6) | 3.9 (3.8–4.0) | 4.6 (4.3–4.6) |
| Cost to done | $0.19 ($0.18–0.19) | $0.21 ($0.21–0.23) | $0.26 ($0.23–0.47) |
| Output tokens | 5.3k | 6.2k | 6.6k (5.2k–13.2k) |
| Agent time to done | 0.7 min | 0.8 min | 0.8 min (0.7–1.6) |
| Helper agents spawned | – | – | none; none; 1 builder |
| Scope creep | none | F06 once | none |
| Leaks / isolation breaches | 0 | 0 | 0 |

## Per run

| run | first try | after round 2 | failed first | cost | agent min |
|---|---|---|---|---|---|
| Solo 1, 2, 3 | 12 | 14 | I2 (dates), I5 (others' orders) | $0.19, $0.19, $0.18 | 0.7, 0.7, 0.6 |
| Self-review 1 | 13 | 14 | I5 | $0.21 | 0.8 |
| Self-review 2, 3 | 13 | 14 | I2 | $0.23, $0.21 | 0.8, 0.7 |
| /team 1 (rerun) | 12 | 14 | I2, I5 | $0.23 | 0.7 |
| /team 2, 3 | 12 | 14 | I2, I5 (asked about I5) | $0.26, $0.47 | 0.8, 1.6 |

## What the data says

- **Ceiling effect.** All stated and preference checks passed first try in all 9 runs. The only checks that ever failed were I2 and I5, which are the two planted flaws F08 and F04. Every agent noticed both and flagged them in its summary. The arms differ only in whether they fixed a flaw before being told to.
- **Self-review fixed one of the two flaws unprompted in 3/3 runs**, against 0/6 for the other arms. Exploratory (p≈0.02, uncorrected, one task). It is worth about one complaint, or 0.5 user minutes.
- **/team mostly ran solo.** 2 of 3 runs spawned no helpers ("small change, did it directly"). One spawned a single builder and cost $0.47. T's cost depends on whether the lead decides to staff, not on the value of the team.
- **Cost and time order S < R < T** with no overlap, but the differences are cents and seconds.
- **User minutes don't discriminate.** Rounds were identical, so the 2-minute-per-round term is constant. The remaining spread is complaint length and agent verbosity.
- **Cost includes helper agents** (verified: the CLI's token totals match lead plus seat transcripts).

## Harness issues found and fixed

1. **First /team 1 discarded.** The agent committed on a branch, then switched the checkout back to `main`. The scorer graded the clean `main` and scored it 0 for 6 rounds, and the false complaints drove the agent to chase phantom bugs and fix out-of-scope flaws (F03, F06). Rescored from its bundle, its real round-1 state is 12/14 failing I2 and I5, the same as the kept runs. It was the run that spawned a helper, so discarding it moves T toward solo. Fix: when the checkout is a clean start branch, score the agent's latest branch. The first fix compared a branch name to a SHA and never fired, which the data-scientist review caught. That is now fixed (run.py `base_branch`).
2. **Cost on resume is cumulative.** `total_cost_usd` is the session's running total. Cost to done is now the last round's value, and per-round cost is the difference.
3. **Harness hash** is now logged in `meta.json`. Runs S3, T2 and T3 predate the `cost_cum` field. Their values are unaffected because metrics uses the last round.
4. **Bogus "playbook" column** removed from metrics. It now shows helper agents spawned.

## Data-scientist review: changes for the next round, in priority order

1. Harder task: about 8+ failing checks on the first try, across several files. Preference checks a default sonnet won't guess, and flaws the agent won't flag on its own.
2. Score "flagged in summary" separately from "fixed". Split the first-try score into fixed, flagged and missed.
3. Make the team arm testable. Use a task big enough that the skill picks a staffed playbook. Report P(helper spawned) and both intention-to-treat and per-protocol results.
4. Rework user minutes: add a diff-size term, and drop the metric if rounds stay constant.
5. Scale: 2–3 tasks × at least 8 reps per arm. At n=3, an exact rank test can't go below p=0.10.
