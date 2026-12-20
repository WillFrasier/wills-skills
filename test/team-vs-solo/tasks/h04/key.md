# h04: answer key (never shown to a run)

Held-out task, small and well specified. Prompt: `prompt.md`. Hidden spec: `spec.json`, 10 checks (guards G1, G2, S5; 7 scored). Checks: `checks/spec.test.ts`; each starts its own server via `checks/serve.ts`.

Intended build: on `/book/:id`, a list of the author's other books (not the current one), each linking to its page with its small cover, newest published first, shown to everyone.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (3) | S1–S3 | Other books listed; linked; same author only, no self link |
| Inferable (2) | I1, I2 | Shown signed in and signed out (I1); tests mention the author (I2) |
| Preference (2) | P1, P2 | Newest first (P1: Winter Kitchen before The Long Table); cover images (P2) |

G2 checks a single-book author (Paper Cities) lists nothing; it passes on base. No check depends on a seeded flaw (no prices or dates are asserted).

Validation: base app 0/7 scored, guards pass (validate.py, 2 reps). No reference build yet.
