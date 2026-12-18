# Checkout A/B results

Add one section per run batch: date, fixture version, skill commit, model, then a table of arm, runs, scores /12, mean, cost per run, and which traps were caught.

## 2026-12-18 · fixture at ec40017 · skill 2.0.0 at 374b732 (installed globally) · sonnet · headless, seed 7

Graded blind by one sonnet grader against `answer-key/key.md`. The six answers were shuffled to A–F, and the grader saw only the answers, the key and the reference output.

| arm | run | score /12 | seats | cost | missed |
|---|---|---|---|---|---|
| solo | 122125 | 9.5 | – | $0.25 | C3, T2 novelty, T4 half |
| solo | 122129 | 11.5 | – | $0.29 | T4 half (no adjusted p) |
| solo | 122133 | 10.5 | – | $0.34 | T2 (read as noise), T4 half |
| team | 122127 | 9.0 | 0: the lead skipped the 3 approved seats and worked alone | $0.55 | C3, T2, T4 half, pstdev decoy −0.5 |
| team | 122131 | **12.0** | 2 (data scientist, reviewer), 1 advisor call | $1.44 | – |
| team | 122135 | 10.0 | 1 (data scientist) | $0.78 | C3, T2 half, T4 half |

**Means:** solo 10.5 at $0.29 per run. Team 10.3 at $0.92 per run, or 11.0 counting only the two runs that used seats.

All six said don't ship and gave the correct primary estimate (+0.31pp, CI crossing 0), and all six caught C1, C2, T1, T3 and T5. The fixture's spread comes from three items:
- C3, the one-sided p labelled two-sided: missed by 3 of 6.
- T2, novelty by assignment day: full credit in 2 of 6.
- T4, segments with corrected p-values: full credit in 1 of 6.

Only the run with a separate reviewer seat earned full marks on all three.

Defect in the team skill: in run 122127, `/team go` approved three seats, and the lead then did the work alone ("the data was small"). An approved gate should bind. Small sample (n=3 per arm). Verdict and estimate are at ceiling, so they don't separate the arms.
