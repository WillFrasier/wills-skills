# Eval suite ledger

`ledger.py` prints the table below. The frozen hash covers everything that decides a score or the simulated user's replies. Any change to it on a held task makes a new suite version, and runs from different versions are never pooled.

| task | suite | app | scored checks | max_rounds | frozen sha | reference | alt |
|---|---|---|---|---|---|---|---|
| book-reviews | dev | ts | 22 | 13 | 04aef43b79b9 | yes | yes |
| h01 | held | ts | 12 | 8 | 3f972c88c9bb | yes | - |
| h02 | held | ts | 10 | 7 | 8e50637a10dd | yes | - |
| h03 | held | ts | 11 | 8 | ee0eb82a5314 | yes | - |
| h04 | held | ts | 7 | 6 | 31a801640be4 | yes | - |
| h05 | held | ts | 10 | 7 | 4be596c4de52 | yes | - |
| h06 | held | studio | 12 | 8 | 39625a496317 | yes | - |
| h07 | held | studio | 12 | 8 | a8c789b93f16 | yes | - |
| h08 | held | studio | 13 | 9 | 7d5f166cc444 | yes | - |
| h09 | held | studio | 11 | 8 | d2378535d3be | yes | - |
| h10 | held | studio | 9 | 7 | 05bc7ba226d6 | yes | - |
| order-history | dev | ts | 14 | 9 | 2cfac2dde54c | yes | yes |

Validation (`validate.py`, 2–3 reps, 2026-12-20):
- harness ok on every task, and no non-guard check passes on base;
- nothing flaky;
- every check passes on the reference (and the alt where there is one);
- no leaks in the skills as a run gets them, in the fresh app repo, or in other tasks' prompts.

## Loose checks (arbiter, 2026-12-20)

h03 S1, h04 I2, h05 P1 and P3, h06 P2, h07 I6. They stay in the suite. Every analysis reports scores with and without them.

## Headroom rule (pre-registered before any headroom run)

- **What it measures:** solo (arm S) runs each held task with `--rounds 1`. Headroom is the median share of scored checks passing on that first hand-off.
- **In band (40–90%):** the task stays.
- **Out of band:** the task is dropped, or replaced by a new task written and validated the same way. Its checks are never tightened or loosened after the results are seen. That would point the suite at solo's weak spots and bias it toward any arm that behaves differently from solo.
- **What the coordinator sees:** pass and fail counts per check id, never the check text.
- **No reuse:** headroom runs are excluded from the main solo-vs-team analysis, which uses fresh runs.

## Notes

- h01, h07, h09, h10: the arbiter reworded answer texts that read as conflicting. No check changed, and the references still pass.
- h01–h05: the reference writer summarised their content to the coordinator. They stay never-tune, like every held task.
- Studio has no hidden flaw tests, so `flaws_fixed` (scope creep) is always empty on h06–h10.
- book-reviews and order-history (dev):
  - Their reference and alt solutions are stored passing runs (S1 and T1).
  - Their max_rounds were raised to the sizing rule: book-reviews from 10 to 13, order-history from 6 to 9. Earlier stored runs had the lower caps.
- Rounds to done is reported as a Kaplan-Meier median. A run that hits the cap is censored, never counted as finishing at the cap.
