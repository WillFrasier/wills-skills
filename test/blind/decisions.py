#!/usr/bin/env python3
"""Splits a final diff into the code decisions the grader rates. One fixed model and prompt for both arms.

Each decision: {"title": neutral one-line description, "files": [paths], "hunks": [hunk text]}. Without a model
(tests, or BLIND_NO_EXTRACT=1) every changed file is one decision.
"""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "team-vs-solo"))
from scrub import scrub  # noqa: E402

PROMPT = ("Below is a code diff. List the 3 to 7 most important design decisions it makes, as a reviewer would "
          "name them (for example: 'credits are frozen by moving their expiry date', 'booked classes inside the pause "
          "are cancelled with a refund'). Describe what the code does, neutrally: no praise, no criticism, no guess "
          "about who wrote it. For each, name the changed files it lives in. Reply with JSON only: "
          '{"decisions": [{"title": "...", "files": ["..."]}]}\n\n---\n')


def files(patch):
    """path -> list of hunk texts."""
    out, cur = {}, None
    for chunk in re.split(r"(?m)^(?=diff --git )", patch or ""):
        m = re.match(r"diff --git a/(\S+) b/(\S+)", chunk)
        if m:
            cur = m.group(2)
            out[cur] = [h for h in re.split(r"(?m)^(?=@@ )", chunk)[1:]] or [chunk]
    return out


def by_file(patch):
    return [{"title": f"Changes in {p}", "files": [p], "hunks": h} for p, h in files(patch).items()]


def extract(patch, use_model=True):
    fs = files(patch)
    if not fs:
        return []
    if not use_model or os.environ.get("BLIND_NO_EXTRACT"):
        return by_file(patch)
    import run as harness
    with tempfile.TemporaryDirectory(prefix="blind-dec-") as cwd:
        r = subprocess.run([os.environ.get("BLIND_CLAUDE") or harness.CLAUDE, "-p", PROMPT + patch[:60000],
                            *harness.flags("haiku"), "--tools", ""], cwd=cwd, env=harness.clean_env(cwd),
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
    try:
        res = harness.parse(r.stdout).get("result", "")
        dec = json.loads(re.search(r"\{.*\}", res, re.S).group(0))["decisions"]
    except (ValueError, AttributeError, KeyError, TypeError):
        return by_file(patch)
    out = []
    for x in dec[:7]:
        fl = [f for f in x.get("files", []) if f in fs]
        out.append({"title": scrub(str(x.get("title", ""))), "files": fl, "hunks": [h for f in fl for h in fs[f]]})
    return out or by_file(patch)
