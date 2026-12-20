# h10: answer key (never shown to a run)

Category: small, clear change. Prompt (prompt.md): a level filter on /schedule through `?level=`, with links to pick a level, kept across week paging.

The hidden spec is `spec.json`: 11 checks, 2 guards (G1, S5) and 9 scored. Checks are in `checks/spec.test.ts`. Every check starts its own server (`checks/serve.ts`, which imports the exported `handle` from `src/server.ts` and listens on port 0) with the clock pinned to Mon 9 Mar 2026 07:30 UTC. The harness reads the schedule's HTML; a level choice counts whether it is a link or a GET form (select or radios) that targets /schedule.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (5) | S1–S4, S6 | beginner hides intermediate classes, intermediate hides beginner ones, a way to pick each level on /schedule, the next-week (S4) and previous-week (S6) links keep the level |
| Inferable (3) | I1–I3 | a link back to all levels that keeps the week (I1), level choices keep the week being viewed (I2), tests mention the level filter (I3, scored by score.py) |
| Preference (1) | P1 | each level also includes All-levels classes |

Complaint order is spec order. Cap: 7 rounds (2 + ceil(9/2)).

`in_path_flaws`: none. The schedule route touches none of R1–R5.

Fixture notes: class types 1, 3 and 5 are All levels, 2 (Spin Intervals) is intermediate, 4 (Mat Pilates) is beginner. Week of 16 Mar holds 302 (Mat Pilates) and 303 (Spin Intervals), which S4 uses; S6 pages back from it.

"8–10 checks" was read as scored checks: 9 scored, 11 with the guards.

## Validation (scratch builds, not in the repo)

| Build | Score |
|---|---|
| Base app | 0/9 scored (guard G1 passes) |
| Reference sketch (links and level-aware week links) | 8/8 on spec.test.ts (I3 and S5 come from score.py) |
