#!/usr/bin/env python3
"""Prints the frozen-suite table for results/suite.md: one hash per task over everything that decides a score
or the simulated user's replies (checks/ files; every check's id, kind, what, complaint, answer; default_answer,
complaints_per_round, max_rounds, tests_check). A changed hash means a new suite version."""
import glob, hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = ("default_answer", "complaints_per_round", "max_rounds", "tests_check")
print("| task | suite | app | scored checks | max_rounds | frozen sha | reference | alt |")
print("|---|---|---|---|---|---|---|---|")
for p in sorted(glob.glob(f"{HERE}/tasks/*/spec.json")):
    t, s = p.split("/")[-2], json.load(open(p))
    if s.get("suite") == "smoke":
        continue
    h = hashlib.sha256(json.dumps([{k: s.get(k) for k in KEYS},
                                   [[c.get(k) for k in ("id", "kind", "what", "complaint", "answer")] for c in s["checks"]]]).encode())
    for f in sorted(glob.glob(f"{HERE}/tasks/{t}/checks/*")):
        h.update(open(f, "rb").read())
    yes = lambda n: "yes" if os.path.exists(f"{HERE}/tasks/{t}/{n}.patch") else "-"
    print(f"| {t} | {s['suite']} | {s.get('app', 'ts')} | {sum(c['kind'] != 'guard' for c in s['checks'])} | {s['max_rounds']} "
          f"| {h.hexdigest()[:12]} | {yes('reference')} | {yes('alt')} |")
