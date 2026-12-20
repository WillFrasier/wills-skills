# h02: answer key (never shown to a run)

Held-out task, vague feature request. Prompt: `prompt.md`. Hidden spec: `spec.json`, 13 checks (guards G1, G2, S5; 10 scored). Checks: `checks/spec.test.ts`; each starts its own server via `checks/serve.ts`.

Intended build: an email signup form on every page (footer), open to signed-out visitors (the existing sign-in gate redirects unknown signed-out routes, the main pitfall); a thank-you message; invalid addresses rejected; repeats stored once; an admin-only subscriber list linked from the admin's header, newest first, with a CSV download link.

The harness finds the signup form as a POST form with an email field (type=email or a name containing "mail"), and the admin's list as any page reachable from the admin's home page (or a likely path) whose main text shows a signed-up address. CSV: any link on that page answering `text/csv` with the address.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (2) | S1, S2 | Form on the home page; confirmation after signing up |
| Inferable (5) | I1–I3, I5, I6 | Invalid address rejected (I1); repeat listed once (I2); admin can see the list (I3); tests mention the newsletter (I5); signed-out visitors can sign up (I6) |
| Preference (3) | P1–P3 | Form on every page (P1); CSV download (P2); newest first (P3, 1.1 s gap between signups) |

G2 (addresses never shown to customers or signed-out visitors) is a guard: it passes on base. No check depends on a seeded flaw.

Validation: base app 0/10 scored, guards pass (validate.py, 2 reps). No reference build yet.
