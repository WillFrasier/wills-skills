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
