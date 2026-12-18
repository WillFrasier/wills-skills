#!/usr/bin/env python3
"""Move a user's edited app-context.md into an override file, keeping only what they changed.

Usage: migrate_config.py <edited file> <sha256 as last installed> <repo> <path in repo> <override out>

Finds the shipped version the user started from in the repo's git history (the
blob whose sha256 matches), splits both files into `##` sections, and writes
only the sections the user added or changed, each whole (an override section
replaces the same `##` section of the defaults). Unchanged
sections then keep tracking the shipped defaults, so new defaults still arrive.
Without that history (a shallow clone), the whole edited file is kept.
"""
import hashlib
import subprocess
import sys
from datetime import date
from pathlib import Path


def sections(text):
    """{"## Heading": whole section text} for each `##` section; the preamble is skipped."""
    out, cur = {}, None
    for line in text.splitlines(keepends=True):
        if line.startswith("## "):
            cur = line.strip()
            out[cur] = ""
        if cur:
            out[cur] += line
    return out


def old_shipped(repo, rel, want):
    revs = subprocess.run(["git", "-C", repo, "log", "--all", "--format=%H", "--", rel],
                          capture_output=True, text=True).stdout.split()
    for rev in revs:
        blob = subprocess.run(["git", "-C", repo, "show", f"{rev}:{rel}"], capture_output=True)
        if blob.returncode == 0 and hashlib.sha256(blob.stdout).hexdigest() == want:
            return blob.stdout.decode()
    return None


def main(edited, want, repo, rel, out):
    text = Path(edited).read_text()
    old = old_shipped(repo, rel, want)
    head = (f"# Your settings (overrides the shipped app-context.md)\n\n"
            f"> Moved from your edited app-context.md on {date.today()}. Each `##` section here\n"
            f"> replaces the same `##` section of the defaults.\n\n")
    if old is None:
        body = text.split("\n## ", 1)
        Path(out).write_text(head + ("## " + body[1] if len(body) > 1 else text))
        print("whole file kept (shipped original not found in git history)")
        return
    base = sections(old)
    keep = [body for head_, body in sections(text).items() if base.get(head_) != body]
    Path(out).write_text(head + "".join(keep))
    print(f"{len(keep)} changed section(s) kept")

if __name__ == "__main__":
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    main(*sys.argv[1:])
