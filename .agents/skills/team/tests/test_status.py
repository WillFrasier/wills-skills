#!/usr/bin/env python3
"""Regression checks for scripts/status.py on the stage 3 log.

Run: python3 tests/test_status.py
The stage 3 log has a group "team | done | ASK 1" line and a jump of nine hours
between jobs; status.py must close the ASK 1 spans on that line and show only
the latest job by default.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE.parent / "scripts" / "status.py"
FIXTURE = HERE / "fixtures" / "stage3"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE), *args],
                          capture_output=True, text=True, check=True).stdout


def check(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")


latest = run()
check("TASK 2" in latest.splitlines()[0], "default view covers the latest job")
check("(10m wall)" in latest, "TASK 2 spans 10 minutes")
check("9h" not in latest, "no nine-hour spans in the latest job view")
rows = {l.split()[0]: l for l in latest.splitlines()[3:] if l.strip()}
check(set(rows) == {"dev", "critic", "reviewer", "qa"}, "one row per seat")
check("busy 3m" in rows["dev"], "dev busy 3m on TASK 2")

full = run("--all")
check("9h42m wall" in full, "--all covers the whole history")
check("busy 9h" not in full, "the team done line closes ASK 1 for every seat")
import shutil, tempfile
with tempfile.TemporaryDirectory() as tmp:
    bad = Path(tmp) / "stage3"
    shutil.copytree(FIXTURE, bad)
    roster = bad / "roster.md"
    lines = roster.read_text().splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith("| dev "))
    lines[i] = lines[i].rstrip().rstrip("|") + "|  |"
    roster.write_text("\n".join(lines) + "\n")
    r = subprocess.run([sys.executable, str(SCRIPT), str(bad)], capture_output=True, text=True, check=True)
    check("roster row 'dev' has 11 cells" in r.stderr, "an extra roster cell is warned about")
    clean = subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE)], capture_output=True, text=True, check=True)
    check("warning" not in clean.stderr, "a 10-cell roster gives no warning")
    ledger = Path(tmp) / "spend.md"
    env = dict(os.environ, PROACTIVE_SPEND_LEDGER=str(ledger))
    rec = lambda: subprocess.run([sys.executable, str(SCRIPT), str(FIXTURE), "--record", "stage3-2"],
                                 capture_output=True, text=True, check=True, env=env).stdout
    check("spend: nothing to record" in rec(), "--record with no cost writes nothing")
    check(not ledger.exists(), "no ledger row for a zero cost")
    ledger.write_text("time | usd | task | repo | what\n2099-01-01T00:00:00 | 0.40 | stage3-2 | x | team TASK 2\n")
    check("stage3-2 already recorded" in rec(), "--record does not record a task twice")
    check(ledger.read_text().count("stage3-2") == 1, "ledger keeps one row per task")
print("ok")
