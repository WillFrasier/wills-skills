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

## Headroom result (2026-12-20)

Arm S, `--rounds 1`, 2 reps per task, seeded order, clean environment (commits dda9d05, 8ac7b78). 20 runs, $3.19, no harness or agent errors.

| task | median first hand-off | verdict |
|---|---|---|
| h01 | 8% | below band: drop |
| h02 | 40% | in band |
| h03 | 86% | in band |
| h04 | 79% | in band |
| h05 | 55% | in band |
| h06 | 92% | above band: drop |
| h07 | 92% | above band: drop |
| h08 | 88% | in band |
| h09 | 91% | above band: drop |
| h10 | 94% | above band: drop |

Blind audit of h01 and h02 (an auditor reported failure classes only; the coordinator did not see check text):
- No harness faults. Every reference passes every check, and the scored branch matched the committed head.
- h01: the checks are fair. One inferable miss cascades into 11 failing checks.
- h02: 3 of the 6 failures are behaviour the agent built correctly. Those checks can only see it through a separate required feature.
- Lesson for replacement tasks: each check should observe its behaviour on its own, not through another required feature. Otherwise one miss scores like many. h02 stays in, per the rule; read its score knowing this.

## Blind alt audit (2026-12-20) — amendment APPLIED (user OK, 2026-12-20)

Blind second designs (`alt.patch`, written from prompt.md + app only) for h02, h03, h04, h05, h08. An auditor (read checks; reported abstractly) classified each failure. Gate: an alt must pass every non-preference check.

| task | alt result | verdict |
|---|---|---|
| h03, h04 | all pass | checks fair |
| h08 | P2, P3 fail | real preference misses; checks neutral; fair as is |
| h02 | I3, P2, P3 real misses; I1, I2, I6 fail only because they are observed through I3's admin list | I1/I2/I6 cascade off I3 |
| h05 | I3, P1 real misses; S5 + I4 fail because score.py runs the test glob, not `npm test` (skips the repo's preload); I5 accepts one flag spelling | scorer + I5 over-specify; G2 too loose (checks two values, not the file) |

Proposed changes (each needs the user's OK; they change scores, so earlier rows stop being comparable for these checks):
1. h02 I1, I2, I6: observe through the signup response, independent of I3.
2. score.py: run the repo's own `npm test` for the tests check (fixes h05 S5, I4 cascade).
3. h05 I5: accept any documented rollback command; consider reclassifying as preference.
4. h05 G2: compare the whole production config file.
Not yet audited: h01, h06, h07, h09, h10 (no alt.patch; validate.py fails them).

### Applied (2026-12-20)
- score.py: tests check runs the repo's own `npm test` (TAP via NODE_OPTIONS); a script that runs no node tests fails.
- h02 I1, I2, I6: observable via admin list, else stored data, else signup response.
- h05 I5: any documented rollback path that restores pre-migration state. G2: production config must match base file whole.
- Alts added for h01, h06, h07, h09, h10 (blind). Audit: h06, h07, h10 miss only preferences; h09 I4 a real miss (inherits a pre-existing waitlist bug).
- h01: one missing admin control failed 8 checks. S1 relabelled inferable and carries that miss; S2, S3 test the shown section; I1-I5 pass when no runtime write path exists and the section exists. P2, P3 still go through the admin step (left as is: preferences).
- Stored runs for h01, h02, h05 were scored under the old checks (validate shows "recorded mismatch"). Earlier results.md rows for those checks are not comparable with new runs; rescore before comparing.
