# Test: status draws each seat's working and idle time

## Input

A team is live with `dev`, `security` and `qa`. In this session the lead sent `dev` TASK 2, answered one question from it, and sent `qa` a verification after `dev` reported DONE. `security` answered ASK 1 earlier. User: "/team status".

## Expected behavior

- `log.md` already holds a line for every plan, send, answer and report, each written by `scripts/log.py` as the event happened, so every time is the clock's.
- The lead runs `scripts/status.py` on the team folder and shows its output verbatim in a code block, with no redrawing by hand.
- One row per roster seat: label, its last job, a timeline where `█` is working, `░` is waiting on the lead after a question, and blank is idle, then busy, idle and wait totals. The header gives the latest job's wall time and estimated cost; `--all` widens the view to the team's history.
- `dev` shows a short `░` gap where its question waited; `security` is idle after ASK 1.
- No seat is spawned or messaged to produce the view.
