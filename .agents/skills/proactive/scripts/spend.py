#!/usr/bin/env python3
"""Spend ledger: every paid call or purchase an agent makes, one line each.

Usage:
  spend.py add <usd> <what> [--task <id>]   record a spend (repo and time added for you)
  spend.py today                            total spent today (local date), in USD
  spend.py task <id>                        total spent on one task, in USD

The ledger is ~/.agents/proactive/spend.md, or $PROACTIVE_SPEND_LEDGER.
Compare the totals with the caps in the Autonomy section of app-context.md.
"""
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HEADER = "time | usd | task | repo | what\n"


def ledger():
    return Path(os.environ.get("PROACTIVE_SPEND_LEDGER") or Path.home() / ".agents/proactive/spend.md")


def rows():
    path = ledger()
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines()[1:]:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 5:
            try:
                out.append((parts[0], float(parts[1]), parts[2]))
            except ValueError:
                pass
    return out


def repo_name():
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(r.stdout.strip()).name if r.returncode == 0 else "-"


def main(argv):
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    task = "-"
    if "--task" in args:
        i = args.index("--task")
        task = args[i + 1]
        args = args[:i] + args[i + 2:]
    if cmd == "add" and len(args) >= 2:
        usd = float(args[0])
        what = " ".join(args[1:]).replace("|", "/").replace("\n", " ")
        path = ledger()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            if f.tell() == 0:
                f.write(HEADER)
            f.write(f"{datetime.now().strftime('%Y-%m-%dT%H:%M:%S')} | {usd:.2f} | {task} | {repo_name()} | {what}\n")
        print(f"today {sum(u for t, u, _ in rows() if t.startswith(datetime.now().strftime('%Y-%m-%d'))):.2f}")
    elif cmd == "today":
        day = datetime.now().strftime("%Y-%m-%d")
        print(f"{sum(u for t, u, _ in rows() if t.startswith(day)):.2f}")
    elif cmd == "task" and len(args) == 1:
        print(f"{sum(u for _, u, k in rows() if k == args[0]):.2f}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
