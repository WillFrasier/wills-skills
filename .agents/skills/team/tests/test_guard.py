#!/usr/bin/env python3
"""guard.py blocks a team seat spawn that start.py did not set up, and lets everything else through.

Run: python3 tests/test_guard.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
GUARD = SKILL / "scripts" / "guard.py"
START = SKILL / "scripts" / "start.py"
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def hook(cwd, agent, prompt="Your name: dev."):
    p = {"tool_name": "Agent", "cwd": str(cwd), "tool_input": {"subagent_type": agent, "prompt": prompt}}
    return subprocess.run([sys.executable, str(GUARD)], input=json.dumps(p), capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / ".git" / "info").mkdir(parents=True)
    check(hook(root, "general-purpose").returncode == 0, "non-team agents pass")
    r = hook(root, "team-builder")
    check(r.returncode == 2 and "start.py" in r.stderr, f"no team: blocked: {r.stderr}")
    subprocess.run([sys.executable, str(START), "--slug", "t", "--task", "x", "--playbook", "solo", "--q", "8", "--size", "S",
                    "--signals", "scout=-", "--signals", "dev=-", "--signals", "reviewer=-", "--root", str(root)],
                   capture_output=True, check=True)
    spec = (root / ".team/t/seats/dev.md").read_text()
    check(hook(root, "team-builder", spec).returncode == 0, "spawn from start.py's spec passes")
    r = hook(root, "team-reader", "Your name: ghost.")
    check(r.returncode == 2 and "roster" in r.stderr, f"unknown seat blocked: {r.stderr}")
    r = hook(root, "team-reader", "review this diff")
    check(r.returncode == 2, "a prompt naming no seat is blocked")
    (root / ".team/t/log.md").write_text("time | seat | event | job | note\n")
    check(hook(root, "team-builder", spec).returncode == 2, "no plan line: blocked")
    bad = subprocess.run([sys.executable, str(GUARD)], input="not json", capture_output=True, text=True)
    check(bad.returncode == 0, "a malformed payload never blocks")

if fails:
    sys.exit("FAIL:\n" + "\n".join(fails))
print("ok")
