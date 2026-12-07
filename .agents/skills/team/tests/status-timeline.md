# Test: status draws each seat's working and idle time

## Input

A team is live with `dev`, `security` and `qa`. In this session the lead sent `dev` TASK 2, answered one question from it, and sent `qa` a verification after `dev` reported DONE. `security` answered ASK 1 earlier. User: "/team status".

## Expected behavior

- `log.md` already holds a timed line for every send, answer and report, in the format from `protocol.md` (Log), written as each event happened.
- The lead runs `scripts/status.py` on the team folder and shows its output verbatim in a code block, with no redrawing by hand.
- One row per roster seat: label, its last job, a timeline where `█` is working, `░` is waiting on the lead after a question, and blank is idle, then busy, idle and wait totals.
- `dev` shows a short `░` gap where its question waited; `security` is idle after ASK 1.
- No seat is spawned or messaged to produce the view.
