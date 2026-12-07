#!/usr/bin/env python3
"""UserPromptSubmit hook: route follow-up messages to a live team's lead.

Registered by the team skill's frontmatter, so it runs on every prompt after
/team was used in the session. It prints nothing (and costs nothing) unless a
team in this repo is live and awake.

A team is awake while its last activity (the newest log.md line, or the last
message this hook routed) is within its idle timeout: 30 minutes, or the
minutes on a roster.md line "idle timeout: <minutes>". Past it, the hook puts
the team to sleep once: it appends an "asleep" line to log.md, tells the
session, and stops routing. The roster stays live, so "/team ..." wakes it.

Prompts that start with "/" are left alone: explicit commands route themselves.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_IDLE_MINUTES = 30
TIME = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \|")


def find_teams(cwd):
    for d in [cwd, *cwd.parents]:
        if (d / ".team").is_dir():
            return [r.parent for r in sorted((d / ".team").glob("*/roster.md"))
                    if re.search(r"^status: live\s*$", r.read_text(), re.M)]
        if (d / ".git").exists():
            break
    return []


def last_activity(log):
    """Time of the newest event line that is not a sleep marker, and whether the team is asleep."""
    if not log.exists():
        return None, False
    lines = [l for l in log.read_text().splitlines() if TIME.match(l)]
    asleep = bool(lines) and "| asleep |" in lines[-1]
    for line in reversed(lines):
        if "| asleep |" not in line:
            return datetime.fromisoformat(TIME.match(line).group(1).replace("Z", "+00:00")), asleep
    return None, asleep


def idle_minutes(folder):
    m = re.search(r"^idle timeout: (\d+)", (folder / "roster.md").read_text(), re.M)
    return int(m.group(1)) if m else DEFAULT_IDLE_MINUTES


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    if data.get("prompt", "").lstrip().startswith("/"):
        return
    now = datetime.now(timezone.utc)
    awake, slept = [], []
    for folder in find_teams(Path(data.get("cwd") or ".").resolve()):
        log, beat = folder / "log.md", folder / ".heartbeat"
        t, asleep = last_activity(log)
        if asleep:
            continue
        if beat.exists():
            b = datetime.fromtimestamp(beat.stat().st_mtime, timezone.utc)
            t = max(t, b) if t else b
        if t is None:
            continue
        limit = idle_minutes(folder)
        idle = (now - t).total_seconds() / 60
        if idle <= limit:
            beat.touch()
            awake.append((folder, round(idle)))
        else:
            with log.open("a") as f:
                f.write(f"{now:%Y-%m-%dT%H:%M:%SZ} | lead | asleep | - | no activity for {limit}m\n")
            slept.append((folder, limit))

    notes = []
    for folder, limit in slept:
        notes.append(f"Team `{folder.name}` ({folder}) went to sleep after {limit} minutes "
                     f"without activity; this message is not routed to it. Its roster and seat "
                     f"specs are kept. If the message looks meant for the team, say in one line "
                     f"that `/team …` wakes it.")
    if awake:
        names = ", ".join(f"`{f.name}` ({f}, last activity {m}m ago)" for f, m in awake)
        skill = Path(__file__).resolve().parent.parent / "SKILL.md"
        notes.append(
            f"A team is live in this repo: {names}. You are its lead. Handle this message "
            f"under the team skill ({skill}; reread it if it is not in your context): a build "
            f"request is `/team do`, a question for the team is `/team ask`, a status request "
            f"is `/team status`, and a follow-up on the team's last task or report goes to "
            f"the seats that did it. Answer it yourself only when it is clearly not about the "
            f"team's work. With more than one live team, pick the one whose roster fits the "
            f"message, or ask.")
    if notes:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": "\n\n".join(notes)}}))


if __name__ == "__main__":
    main()
