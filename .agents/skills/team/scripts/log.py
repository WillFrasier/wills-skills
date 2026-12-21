#!/usr/bin/env python3
"""Append one timed event to a team's log.md, stamped with the current UTC time.

Usage: log.py <team folder> <seat> <event> <job> [note...]

  log.py .team/shelf lead plan "TASK 3" "discount code"
  log.py .team/shelf dev start "TASK 3" "build SHELF10"
  log.py .team/shelf dev done "TASK 3" "29 tests, 984d98f"
  log.py .team/shelf team done "ASK 2" "all 4 reported"   # closes every seat on ASK 2

Events: plan (the lead starts a task or ask), start, answer, done, question,
blocked. Jobs are "TASK <n>" or "ASK <n>". The time always comes from the
clock, never from the caller.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

EVENTS = {"plan", "start", "answer", "done", "question", "blocked"}


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    folder, seat, event, job = sys.argv[1:5]
    try:
        print(append(folder, seat, event, job, " ".join(sys.argv[5:])))
    except ValueError as e:
        sys.exit(str(e))


def append(folder, seat, event, job, note=""):
    note = note.replace("|", "/").replace("\n", " ")
    if event not in EVENTS:
        raise ValueError(f"unknown event {event!r}; use one of {', '.join(sorted(EVENTS))}")
    log = Path(folder) / "log.md"
    t = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = f"{t} | {seat} | {event} | {job} | {note}".rstrip()
    # One append-mode open, so two seats creating the log at once cannot erase a line.
    with log.open("a") as f:
        if f.tell() == 0:
            f.write("time | seat | event | job | note\n")
        f.write(line + "\n")
    return line


if __name__ == "__main__":
    main()
