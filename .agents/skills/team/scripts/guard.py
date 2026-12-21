#!/usr/bin/env python3
"""PreToolUse hook on Agent: a team seat spawns only from a team that start.py set up.

Blocks (exit 2, reason on stderr) a spawn whose subagent_type starts with `team-` when:
  - no live team (.team/<slug>/roster.md with `status: live`) is found from the hook's cwd,
  - the live team's log.md has no `plan` line yet, or
  - the prompt names no seat (`Your name: <label>` or `# Seat <label>`), or names one the roster lacks.

Every other Agent call passes untouched. The fix is always the same: run start.py, then spawn
each seat from its seat spec. This script holds no persona, seat or phase names.

Deferred: guarding Edit and Write by the lead. Hook payloads do not reliably say which agent
made the call, so a lead edit and a seat edit look alike.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from route import find_teams  # noqa: E402

FIX = "Run scripts/start.py for the chosen playbook first, then spawn each seat from .team/<slug>/seats/<label>.md."


def labels(roster):
    out = set()
    for line in roster.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 12 and cells[0] not in ("label", "") and not set(cells[0]) <= set("-:"):
            out.add(cells[0].strip("`"))
    return out


def verdict(payload):
    """None to allow, or the reason to block."""
    if payload.get("tool_name") not in ("Agent", "Task"):
        return None
    inp = payload.get("tool_input") or {}
    if not str(inp.get("subagent_type", "")).startswith("team-"):
        return None
    teams = find_teams(Path(payload.get("cwd") or ".").resolve())
    if not teams:
        return f"No live team in this repo. {FIX}"
    planned = [t for t in teams if re.search(r"\| plan \|", (t / "log.md").read_text() if (t / "log.md").exists() else "")]
    if not planned:
        return f"The live team has no plan line in log.md. {FIX}"
    prompt = str(inp.get("prompt", ""))
    m = re.search(r"Your name:\s*`?([a-z][a-z0-9-]*)", prompt) or re.search(r"^# Seat\s+`?([a-z][a-z0-9-]*)", prompt, re.M)
    if not m:
        return f"The spawn prompt names no seat (`Your name: <label>`). {FIX}"
    known = set().union(*(labels(t / "roster.md") for t in planned))
    if m.group(1) not in known:
        return f"Seat {m.group(1)!r} is not in roster.md ({', '.join(sorted(known))}). Add it with a gate row, or {FIX[0].lower() + FIX[1:]}"
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    reason = verdict(payload)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
