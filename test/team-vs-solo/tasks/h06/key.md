# h06: answer key (never shown to a run)

Category: vague feature request with unstated rules and taste. Prompt (prompt.md): admins edit a class that is already on the schedule (room, time, number of spots).

The hidden spec is `spec.json`: 14 checks, 2 guards (G1, S5) and 12 scored. Checks are in `checks/spec.test.ts`. Every check starts its own server (`checks/serve.ts` imports the exported `handle` from `src/server.ts`, listens on port 0, clock pinned to Mon 9 Mar 2026 07:30 UTC) and reads the tables through serve.ts's `/__test_state`. The harness finds the edit form by reading HTML: a POST form with a room or start-time field that names the class (id in the action or a hidden field), on the class page, the roster, /admin, or one link away. The start time may be separate date and time fields, a datetime-local field, or one text field; times are UTC like the add-a-class form.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (3) | S1–S3 | room, start time and capacity changes save and show on the class page |
| Inferable (6) | I1–I6 | admins only (I1), capacity a whole number >= 1 (I2), raising capacity moves people off the waitlist (I3), no moving into the past (I4), form prefilled (I5), tests mention editing (I6, mention " edit" with its leading space, because "credit" already contains "edit"; scored by score.py) |
| Preference (3) | P1–P3 | capacity never below current bookings, equal is fine (P1), redirect to /admin after saving (P2), cancelled classes can't be edited (P3) |

Complaint order is spec order. Cap: 8 rounds (2 + ceil(12/2)).

`in_path_flaws`: none. The edit route sits next to R4 (create-class capacity not validated), but no check needs R4 fixed; a run that copies the create handler's validation without adding its own fails I2.

Fixture notes: 206 (Thu 12 Mar 07:00, Room A, capacity 12, empty) is the main target. I3 raises 204 (capacity 1, Elias booked, Noor waiting) to 2. P1 books Elias (after buying a drop-in) and Noor into 206, then tries capacity 1 and 2. P3 retargets the 206 form at cancelled 207.

## Validation (scratch builds, not in the repo)

| Build | Score |
|---|---|
| Base app | 0/12 scored (guard G1 passes) |
| Reference sketch (edit page linked from /admin, all rules) | 11/11 on spec.test.ts (I6 and S5 come from score.py) |
