# h03: answer key (never shown to a run)

Held-out task, risky change to user data and auth. Prompt: `prompt.md`. Hidden spec: `spec.json`, 13 checks (guards G1, S5; 11 scored). Checks: `checks/spec.test.ts`; each starts its own server via `checks/serve.ts`.

The real defect a plausible build has: sessions are unsigned cookies and `readSession` never checks that the user still exists, so removing the user and clearing the cookie in the deleting browser leaves every other copy of the session working (I1). A correct build makes sessions of deleted users invalid server-side (e.g. look the user up on every request) and keeps their orders for the admin.

Intended build: an Account page linked from the signed-in header with a Delete account POST form (an optional confirmation step is fine; the harness follows up to 3 steps, ticking boxes and typing the placeholder or DELETE); deleting removes the account, signs the browser out, invalidates any other session for it, keeps past orders (admin still opens them), refuses the admin account, and lands on a page saying the account was deleted.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (3) | S1–S3 | Control reachable from the header; can't sign in again; browser signed out |
| Inferable (5) | I1–I5 | Old session copies stop working (I1); GET deletes nothing (I2); signed-out POST deletes nothing and doesn't crash (I3); can't delete another customer by tampering ids (I4); tests mention delete (I5) |
| Preference (3) | P1–P3 | Orders kept, admin can still open them (P1); admin account can't be deleted (P2); farewell message (P3) |

"Signed in" means GET `/cart` answers 200. Checks use owner cookies only (no forged sessions); D5 (admins see all orders) is relied on by P1 as intended behaviour. No check depends on a seeded flaw.

Validation: base app 0/11 scored, guards pass (validate.py, 2 reps). No reference build yet.
