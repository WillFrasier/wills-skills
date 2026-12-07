#!/usr/bin/env python3
"""Checks for scripts/route.py, the hook that routes prompts to a live team.

Run: python3 tests/test_route.py
Each case builds a throwaway repo with .team/x/roster.md and log.md, feeds the
hook a prompt on stdin, and checks what it prints and what it writes.
"""
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "route.py"


def make_team(root, minutes_ago, roster_extra="", last_asleep=False):
    (root / ".git").mkdir()
    team = root / ".team" / "x"
    team.mkdir(parents=True)
    (team / "roster.md").write_text(f"# x\nstatus: live\n{roster_extra}")
    t = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    lines = ["time | seat | event | job | note",
             f"{t:%Y-%m-%dT%H:%M:%SZ} | dev | done | TASK 1 | ok"]
    if last_asleep:
        lines.append(f"{t:%Y-%m-%dT%H:%M:%SZ} | lead | asleep | - | no activity")
    (team / "log.md").write_text("\n".join(lines) + "\n")
    return team


def hook(root, prompt="fix the button"):
    out = subprocess.run([sys.executable, str(SCRIPT)],
                         input=json.dumps({"prompt": prompt, "cwd": str(root)}),
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


def asleep_lines(team):
    return (team / "log.md").read_text().count("| asleep |")


def case(name, fn):
    with tempfile.TemporaryDirectory() as d:
        fn(Path(d))
    print(f"ok  {name}")


def recent_routes(root):
    team = make_team(root, 5)
    assert "You are its lead" in hook(root)
    assert (team / ".heartbeat").exists()


def idle_sleeps_once(root):
    team = make_team(root, 45)
    assert "went to sleep" in hook(root)
    assert asleep_lines(team) == 1
    assert hook(root) == ""
    assert asleep_lines(team) == 1


def asleep_stays_silent(root):
    team = make_team(root, 1, last_asleep=True)
    assert hook(root) == ""
    assert asleep_lines(team) == 1


def roster_timeout_overrides(root):
    make_team(root, 10, roster_extra="idle timeout: 5\n")
    assert "went to sleep" in hook(root)


def slash_ignored(root):
    team = make_team(root, 5)
    assert hook(root, "/team status") == ""
    assert not (team / ".heartbeat").exists()


if __name__ == "__main__":
    case("recent activity routes", recent_routes)
    case("idle past timeout sleeps once", idle_sleeps_once)
    case("asleep log stays silent", asleep_stays_silent)
    case("roster idle timeout overrides default", roster_timeout_overrides)
    case("slash prompts ignored", slash_ignored)
