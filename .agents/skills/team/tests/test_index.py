#!/usr/bin/env python3
"""Checks that the playbooks and personas indexes can be switched off by an arm file with no edits:
every playbook and persona has an Enabled row, and every fallback chain ends somewhere that is always on.

Run: python3 tests/test_index.py
"""
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"


def check(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")


def table(text, first_header):
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            if header:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            if cells[0] == first_header:
                header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(dict(zip(header, cells)))
    return rows


# Playbooks
pb_rows = {r["playbook"]: r for r in table((REF / "playbooks" / "index.md").read_text(), "Playbook")}
files = {p.stem for p in (REF / "playbooks").glob("*.md")} - {"index", "patterns"}
check(set(pb_rows) == files, f"one Enabled row per playbook file: missing {files - set(pb_rows)}, extra {set(pb_rows) - files}")
check(all(r["enabled"] == "yes" for r in pb_rows.values()), "every playbook is on by default (arms turn them off)")
for name in pb_rows:
    seen, cur = [], name
    while pb_rows[cur]["simpler"] not in ("–", "-", ""):
        seen.append(cur)
        cur = pb_rows[cur]["simpler"]
        check(cur in pb_rows, f"{name}: simpler {cur!r} is not a playbook")
        check(cur not in seen, f"{name}: simpler chain loops")
    check(cur == "solo", f"{name}: simpler chain ends at solo, not {cur}")

# Personas
pe_rows = table((REF / "personas" / "index.md").read_text(), "Persona")
by_file = {r["file"].strip("`").removesuffix(".md"): r for r in pe_rows}
personas = {p.stem for p in (REF / "personas").glob("*.md")} - {"index"}
check(set(by_file) == personas, f"one row per persona file: {personas ^ set(by_file)}")
check(all(r["enabled"] == "yes" for r in pe_rows), "every persona is on by default")
always = {k for k, r in by_file.items() if r["fallback"].startswith(("–", "-"))}
check(always == {"developer", "release-engineer"}, f"always-on personas: {always}")
for name in by_file:
    seen, cur = [], name
    while cur not in always and cur != "lead":
        seen.append(cur)
        cur = by_file[cur]["fallback"]
        check(cur == "lead" or cur in by_file, f"{name}: fallback {cur!r} is not a persona or lead")
        check(cur not in seen, f"{name}: fallback chain loops")
print("ok")
