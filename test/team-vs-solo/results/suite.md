# Eval suite ledger

Frozen check hashes: sha256 over `spec.json` checks (id, kind, what) plus every file in `checks/`. Any change to a held task's checks after this is a new suite version.

| task | suite | app | scored checks | max_rounds | checks sha | reference | alt | loose checks (arbiter, 2026-12-20) |
|---|---|---|---|---|---|---|---|---|
| book-reviews | dev | ts | 22 | 13 | 3f799ff841e9 | yes | yes | - |
| h01 | held | ts | 12 | 8 | 435fe729e883 | yes | - | - |
| h02 | held | ts | 10 | 7 | 8c2e75ea9f16 | yes | - | - |
| h03 | held | ts | 11 | 8 | e5733020b812 | yes | - | S1 |
| h04 | held | ts | 7 | 6 | 9e1cb998288c | yes | - | I2 |
| h05 | held | ts | 10 | 7 | c1dcdf68a894 | yes | - | P1, P3 |
| h06 | held | studio | 12 | 8 | c00375cb095e | yes | - | P2 |
| h07 | held | studio | 12 | 8 | e4988f2c8827 | yes | - | I6 |
| h08 | held | studio | 13 | 9 | c54a41d8be3e | yes | - | - |
| h09 | held | studio | 11 | 8 | 3799eef468f8 | yes | - | - |
| h10 | held | studio | 9 | 7 | e22cb8ff5bdf | yes | - | - |
| order-history | dev | ts | 14 | 9 | 32c5ec2c6274 | yes | yes | - |

Validation (`validate.py`, 2-3 reps): every task harness ok, no non-guard check passes on base, nothing flaky, every check passes on the reference (and alt), no leaks.

Notes:
- Loose checks stay in the suite; analysis reports scores with and without them as a sensitivity check.
- h01, h07, h09, h10: the arbiter reworded answer texts that read as conflicting. No check changed; references still pass.
- h01-h05 content was summarised to the coordinator by the reference writer. The coordinator treats them as never-tune, like every held task.
- Studio has no hidden flaw tests, so `flaws_fixed` (scope creep) is empty on h06-h10.
- book-reviews and order-history (dev): reference and alt are stored passing runs (S1 and T1).

- book-reviews (10 -> 13) and order-history (6 -> 9): max_rounds raised to the TASKS.md sizing rule on 2026-12-20. Earlier stored runs had the lower cap, so their rounds-to-done are censored there.
