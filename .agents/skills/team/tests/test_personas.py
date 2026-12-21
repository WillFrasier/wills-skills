#!/usr/bin/env python3
"""Every shipped persona has the six fields and an index row; the index names no missing file."""
import re
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "references/personas"
FIELDS = ["Seat when", "Lens", "Owns", "Delivers", "Conformance", "Load"]
index = (DIR / "index.md").read_text()
listed = set(re.findall(r"\| `([a-z-]+\.md)` \|", index))
files = {p.name for p in DIR.glob("*.md")} - {"index.md"}
errors = [f"{f}: missing **{k}**" for f in sorted(files) for k in FIELDS if f"- **{k}**:" not in (DIR / f).read_text()]
errors += [f"{f}: no row in index.md" for f in sorted(files - listed)]
errors += [f"index.md lists {f}, which doesn't exist" for f in sorted(listed - files)]
agent = (DIR.parents[1] / "agents/team-end-user.md").read_text()
errors += [] if "browser_navigate" in agent and "Edit" not in agent and "Grep" not in agent else ["team-end-user: needs browser tools and no code tools"]
if errors:
    sys.exit("FAIL:\n" + "\n".join(errors))
print("ok")
