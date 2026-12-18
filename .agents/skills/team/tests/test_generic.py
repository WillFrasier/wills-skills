#!/usr/bin/env python3
"""The team and proactive skills stay general: no real people's or projects' names.

The names are stored as truncated sha256 hashes, so this file doesn't spell
them out either. Matching is case-sensitive, per word. To ban another name,
add hashlib.sha256(b"<Name>").hexdigest()[:16] to BANNED.
"""
import hashlib
import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
BANNED = {
    "6cef4ccc1019d6ce",
    "466e548a116a07e9",
    "d1289e5a730e1e67",
    "0bdb042a08031394",
    "59b9c0b7e444bb23",
    "dae735d9574223b6",
    "248f1ca4059ee2a7",
    "9e66a118b9a0fb8c",
    "4b23c5040d02a920",
    "96ca075140a52440",
    "c1dcbcb9f804db18",
    "2d230dd35ca869e7",
    "c50d4e10655f9d8f",
    "4675b19e7249de74",
    "96bd923157c73124",
}

hits = []
for skill in ("team", "proactive"):
    for f in sorted((SKILLS / skill).rglob("*")):
        if not f.is_file() or f.suffix not in {".md", ".py", ".sh", ".txt", ""}:
            continue
        for n, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
            for word in re.findall(r"[A-Za-z]+", line):
                if hashlib.sha256(word.encode()).hexdigest()[:16] in BANNED:
                    hits.append(f"{f.relative_to(SKILLS)}:{n}: {word}")
if hits:
    sys.exit("FAIL: real names found:\n" + "\n".join(hits))
print("ok")
