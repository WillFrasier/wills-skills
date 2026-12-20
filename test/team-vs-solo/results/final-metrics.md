Median (min–max) across reps.

| metric | Solo (n=8) | Solo + self-review (n=8) | /team (n=8) |
|---|---|---|---|
| **Reached done** | **8/8** | **7/8** | **8/8** |
| **Est. human minutes to done** | **14.8 (14.5–16.5)** | **15.4 (14.6–31.9)** | **15.1 (14.7–16.1)** |
| Feedback rounds to done | 4 (4–4) | 4 (4–9) | 4 (4–4) |
| Complaints sent | 7 (7–8) | 7 (7–14) | 7 (7–7) |
| Questions answered (spec / other) | 0 (0–2) / 0 (0–1) | 0 (0–1) / 0 (0–1) | 0 (0–2) / 1 (0–2) |
| Regressions (check broke later) | 0 (0–0) | 0 (0–0) | 0 (0–0) |
| First-shot score (of 22) | 15 (14–15) | 15 (14–15) | 15 (14–15) |
|   stated / inferable / preference | 4 (3–4) · 7 (7–7) · 4 (3–4) | 4 (4–4) · 7 (7–7) · 4 (3–4) | 4 (4–4) · 7 (7–7) · 4 (3–4) |
| Final score (of 22) | 22 (22–22) | 22 (21–22) | 22 (22–22) |
| **Cost to done (USD)** | **$0.48 ($0.39–$0.58)** | **$0.56 ($0.45–$0.77)** | **$0.62 ($0.49–$0.74)** |
| Tokens to done (incl. cache reads) | 1244k (988k–1430k) | 1395k (879k–2568k) | 1511k (1114k–2039k) |
| Output tokens | 17.3k (14.6k–22.0k) | 20.4k (19.0k–28.5k) | 20.8k (16.8k–25.2k) |
| **Agent time to done (min)** | **2.0 (1.7–2.6)** | **2.5 (2.2–6.8)** | **2.4 (1.9–3.1)** |
| Words the user read | 913 (882–1200) | 1038 (922–1989) | 988 (936–1145) |
| Planted flaws fixed | F05,F06,F08; F04,F05,F06,F08,F10; F05,F06,F08; F06,F08; F05,F06,F08; F05,F06,F08; F05,F06,F08; F05,F06,F08 | F05,F06,F08; F05,F06,F08,F10; F05,F06,F08; F05,F06,F08; F05,F06,F08; F06,F08; F06,F08,F10; F05,F06,F08 | F05,F06,F08; F05,F06,F08; F06,F08; F05,F06,F08; F05,F06,F08; F06,F08; F06,F08; F06,F08 |
| Scope creep (other flaws fixed) | F05; F04,F05,F10; F05; none; F05; F05; F05; F05 | F05; F05,F10; F05; F05; F05; none; F10; F05 | F05; F05; none; F05; F05; none; none; none |
| Helper agents spawned | none; none; none; none; none; none; none; none | none; none; none; none; none; none; none; none | none; team-builder; none; none; team-builder; team-builder; team-builder; none |
| Committed at end | 8/8 | 8/8 | 8/8 |
| Isolation: global CLAUDE.md / advisor calls | 0 / 0 | 0 / 0 | 0 / 0 |
| Leak hits / paths outside run | 0 / 0 | 0 / 0 | 0 / 0 |
| Harness errors / agent errors | 0 / 0 | 0 / 0 | 0 / 0 |

| run | done | rounds | score by round | complaints → | asked | regressions | human min | cost | agent min |
|---|---|---|---|---|---|---|---|---|---|
| Solo + self-review #1 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.9 | $0.55 | 2.3 |
| Solo + self-review #2 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.8 | $0.48 | 2.2 |
| Solo + self-review #3 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 15.8 | $0.45 | 2.3 |
| Solo + self-review #4 | yes | 5 | 14 → 16 → 18 → 20 → 22 | 8 | P6 | – | 15.8 | $0.61 | 2.8 |
| Solo + self-review #5 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 15.1 | $0.54 | 2.4 |
| Solo + self-review #6 | yes | 5 | 14 → 16 → 18 → 20 → 22 | 8 | P7 | – | 16.2 | $0.59 | 2.7 |
| Solo + self-review #7 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.6 | $0.58 | 6.8 |
| Solo + self-review #8 | no | 10 | 14 → 16 → 18 → 19 → 20 → 21 → 21 → 21 → 21 → 21 | 14 | – | – | 31.9 | $0.77 | 3.6 |
| Solo #1 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.5 | $0.49 | 1.8 |
| Solo #2 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.6 | $0.47 | 2.0 |
| Solo #3 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.6 | $0.45 | 2.0 |
| Solo #4 | yes | 5 | 14 → 16 → 18 → 20 → 22 | 8 | S2,I9 | – | 16.5 | $0.58 | 2.6 |
| Solo #5 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 15.2 | $0.50 | 2.1 |
| Solo #6 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | P7 | – | 14.9 | $0.39 | 1.7 |
| Solo #7 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.6 | $0.46 | 2.0 |
| Solo #8 | yes | 5 | 14 → 16 → 18 → 20 → 22 | 8 | P7 | – | 15.9 | $0.49 | 2.1 |
| /team #1 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.7 | $0.52 | 1.9 |
| /team #2 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | P7,P8 | – | 15.5 | $0.65 | 2.5 |
| /team #3 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.8 | $0.49 | 2.0 |
| /team #4 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | P8 | – | 14.9 | $0.54 | 2.1 |
| /team #5 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | – | – | 14.9 | $0.74 | 3.1 |
| /team #6 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | P1,P7 | – | 16.1 | $0.70 | 2.8 |
| /team #7 | yes | 5 | 14 → 16 → 19 → 21 → 22 | 7 | – | – | 15.2 | $0.70 | 2.7 |
| /team #8 | yes | 5 | 15 → 17 → 19 → 21 → 22 | 7 | P7 | – | 15.9 | $0.59 | 2.4 |
