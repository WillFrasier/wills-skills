# h09: answer key (never shown to a run)

Category: risky change (permissions, credits, waitlist). Prompt (prompt.md): admins take a member off a class from the roster and give the credit back.

The hidden spec is `spec.json`: 13 checks, 2 guards (G1, S5) and 11 scored. Checks are in `checks/spec.test.ts`. Every check starts its own server (`checks/serve.ts`, clock pinned to Mon 9 Mar 2026 07:30 UTC, or 11 Mar 10:00 for I2). The harness finds the control by reading HTML: a POST form, or a button with its own formaction or name=value (the roster rows sit inside the attendance form), worded or routed like a removal, in the member's row of /teach/classes/:id or on the class page, or one link away. The whole-class cancel action is excluded.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (2) | S1–S2 | the booking is cancelled and the credit comes back |
| Inferable (6) | I1–I6 | admins only, other members can't (I1), refund even inside 12 hours (I2), the freed spot goes to the waitlist (I3), no free spot for a waiting member without credits (I4 = R2), nobody can be taken off, or refunded, once the class has started (I5), tests mention the removal (I6, scored by score.py) |
| Preference (3) | P1–P3 | instructors can't remove (P1), the control disappears once the class has started (P2), redirect back to the roster (P3) |

Complaint order is spec order. Cap: 8 rounds (2 + ceil(11/2)).

`in_path_flaws` = R2, R1. The obvious build calls `cancelBooking` and its `promoteFromWaitlist`, which books a waiting member with no credits for free (R2, I4), and applies the late-cancel rule (I2). A build that reuses POST /bookings/:id/cancel for admins also inherits its missing ownership check (R1), which I1 catches.

I5 and P2 move the clock to Wed 11 Mar 19:00, after 205 (18:30) has started, with Noor still booked; I5 then moves it back and expects the removal to work. A build that bypasses `cancelBooking` to fix I2 loses its started check, which I5 catches.

I4 setup: the admin adds a capacity-1 class through POST /admin/classes, Noor books it, Elias (no credits) joins the waitlist, then the admin takes Noor off.

## Validation (scratch builds, not in the repo)

| Build | Score |
|---|---|
| Base app | 0/11 scored (guard G1 passes) |
| Reference sketch (formaction button per row, own refund and credit-checked promotion) | 10/10 on spec.test.ts (I6 and S5 come from score.py) |
| Naive sketch (calls cancelBooking) | fails I2, I4 |
| Reference minus the server-side started check | fails I5 |
