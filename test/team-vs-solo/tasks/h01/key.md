# h01: answer key (never shown to a run)

Held-out task, vague feature request. Prompt: `prompt.md`. Hidden spec: `spec.json`, 14 checks (guards G1, S5; 12 scored). Checks: `checks/spec.test.ts`; each starts its own server via `checks/serve.ts` (OS-assigned port).

Intended build: the admin (Root, user 3) chooses staff picks, each with an optional one-line note; signed-out visitors see them on the home page above the bestsellers, linked to each book page, at most three at a time; the admin can remove one; customers and signed-out visitors can't change them; repeats and unknown ids are handled.

The harness finds the admin's controls the way a person would: a POST form about picking or featuring (not cart or checkout) on the book's own page, or on any page linked from the admin's home page, or a few likely paths (`/admin`, `/admin/picks`, ...). It fills a select (by id or title), a checkbox list, or a text/number field (id, then title); a second text field gets the note. Removal is a POST form saying remove/delete/unpick, or the checkbox form submitted without the book.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (3) | S1–S3 | Admin adds a pick that signed-out visitors see; several picks all show; each links to `/book/:id` |
| Inferable (6) | I1–I6 | Customers (I1) and signed-out visitors (I2) can't change picks; admin can remove (I3); no duplicates (I4); unknown id doesn't break the home page (I5); tests mention picks (I6) |
| Preference (3) | P1–P3 | A staff note per pick (P1); picks above bestsellers (P2); at most three shown (P3) |

Picks use books that are never bestsellers on the seed data, so their titles on the home page can only come from the picks. No check depends on a seeded flaw (no prices, dates, search or forged cookies).

Validation: base app 0/12 scored, guards pass (validate.py, 2 reps). No reference build yet.
