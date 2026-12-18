#!/usr/bin/env python3
"""Unit test for spend.py: totals by day and task, header written once, pipes escaped."""
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "spend.py"


def check(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")


def run(env, *args):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)
    check(r.returncode == 0, f"spend.py {args} exited {r.returncode}: {r.stderr}")
    return r.stdout.strip()


with tempfile.TemporaryDirectory() as d:
    ledger = Path(d) / "sub" / "spend.md"
    env = {**os.environ, "PROACTIVE_SPEND_LEDGER": str(ledger)}
    check(run(env, "today") == "0.00", "empty ledger totals 0.00")
    run(env, "add", "3", "eval run", "--task", "TASK 1")
    run(env, "add", "0.15", "one | judge call", "--task", "TASK 2")
    # An older line from another day must not count toward today.
    with ledger.open("a") as f:
        f.write("2020-01-01T10:00:00 | 9.00 | TASK 1 | x | old\n")
    check(run(env, "today") == "3.15", "today sums only today's lines")
    check(run(env, "task", "TASK 1") == "12.00", "task total spans days")
    check(run(env, "task", "TASK 2") == "0.15", "task total for a second task")
    text = ledger.read_text()
    check(text.count("time | usd") == 1, "header written once")
    check("one / judge call" in text, "pipe in note escaped")
    check(datetime.now().strftime("%Y-%m-%d") in text, "lines are stamped with today's date")
    bad = subprocess.run([sys.executable, str(SCRIPT), "add"], capture_output=True, text=True, env=env)
    check(bad.returncode != 0, "missing args exits non-zero")

print("ok")
