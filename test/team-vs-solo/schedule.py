#!/usr/bin/env python3
"""Runs one arm across many tasks in a seeded, interleaved order (each rep visits every task once, shuffled),
so time-of-day drift doesn't line up with tasks.

Usage: schedule.py --tasks h01,h02,... --arm S --reps N [--rounds N] [--seed S] [--dry]
"""
import os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
tasks, arm, reps = opt("--tasks").split(","), opt("--arm"), int(opt("--reps"))
rng = random.Random(int(opt("--seed", "20261220")))
order = []
for rep in range(1, reps + 1):
    block = tasks[:]
    rng.shuffle(block)
    order += [(t, rep) for t in block]
print("schedule:", " ".join(f"{t}#{r}" for t, r in order), flush=True)
extra = ["--rounds", opt("--rounds")] if opt("--rounds") else []
if "--dry" not in a:
    for t, rep in order:
        subprocess.run([sys.executable, f"{HERE}/run.py", t, arm, "--rep", str(rep), *extra])
