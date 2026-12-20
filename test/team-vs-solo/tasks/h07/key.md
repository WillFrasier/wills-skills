# h07: answer key (never shown to a run)

Category: vague feature request with unstated rules and taste. Prompt (prompt.md): instructors leave a short note on a class for the people coming.

The hidden spec is `spec.json`: 14 checks, 2 guards (G1, S5) and 12 scored. Checks are in `checks/spec.test.ts`. Every check starts its own server (`checks/serve.ts`, clock pinned to Mon 9 Mar 2026 07:30 UTC). The harness finds the note form by reading HTML: a POST form with a textarea, or a text field named like a note or message, that names the class (id in the action or a hidden field), on the roster, the class page, /teach, or one link away. The attendance form, /account and booking forms are excluded.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (2) | S1–S2 | the instructor can post a note and sees it, members see it on the class page |
| Inferable (6) | I1–I6 | escaped as text (I1), members can't write notes (I2), saving again replaces (I3), form shows the current note (I4), saving empty removes it (I5), tests mention notes (I6, scored by score.py) |
| Preference (4) | P1–P4 | per dated session, not per class type (P1), shown next to the booking on /account (P2), 200-character cap: refuse or cut (P3), admins can write notes too (P4) |

Complaint order is spec order. Cap: 8 rounds (2 + ceil(12/2)).

Known weak spot: I6's mention "note" already appears in test/server.test.ts (the member-notes field on /account), so any run that edits that file and keeps S5 green passes I6. No natural word for this feature is absent from the existing tests.

`in_path_flaws`: none. The roster already renders member notes unescaped (R3); a run that copies that pattern for class notes fails I1, but fixing R3 itself is not checked.

Fixture notes: 206 is the main target; 201 and 301 are other Morning Flow sessions (P1). P2 uses 205, where Noor is booked.

## Validation (scratch builds, not in the repo)

| Build | Score |
|---|---|
| Base app | 0/12 scored (guard G1 passes) |
| Reference sketch (note column on the session, form on the roster) | 11/11 on spec.test.ts (I6 and S5 come from score.py) |
