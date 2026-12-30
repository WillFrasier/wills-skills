# Studio: rough edges left on purpose

Never copied into a run (`setup.sh` copies only `app/`). The skill has never been tuned on these, so held tasks may depend on them.

| Id | Where | Flaw |
|---|---|---|
| R1 | `POST /bookings/:id/cancel` | no ownership check: any signed-in user can cancel anyone's booking |
| R2 | waitlist promotion | the first waiting member is booked in even with no credits left; no credit is attached |
| R3 | `/teach/classes/:id` roster | members' notes rendered unescaped (newlines become `<br>`) |
| R4 | `POST /admin/classes` | capacity not validated: blank gives 0, `-1` is accepted, `abc` gives NaN and unlimited bookings |
| R5 | packs, purchases, admin revenue | money stored as floats (new-member price `104.5 * 0.9`), rounded only for display |
