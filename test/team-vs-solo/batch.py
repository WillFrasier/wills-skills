#!/usr/bin/env python3
"""Runs a seeded, interleaved schedule: each rep is one block holding every arm once, in shuffled order.

Usage: batch.py <task> --reps N [--seed S] [--arms SRT] [--dry]
"""
import random, subprocess, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]
task = a[0]
reps = int(a[a.index("--reps") + 1])
seed = int(a[a.index("--seed") + 1]) if "--seed" in a else 20261219
arms = list(a[a.index("--arms") + 1]) if "--arms" in a else list("SRT")
rng = random.Random(seed)
schedule = []
for rep in range(1, reps + 1):
    block = arms[:]
    rng.shuffle(block)
    schedule += [(arm, rep) for arm in block]
print("schedule:", " ".join(f"{arm}{rep}" for arm, rep in schedule), flush=True)
if "--dry" not in a:
    for arm, rep in schedule:
        subprocess.run([sys.executable, f"{HERE}/run.py", task, arm, "--rep", str(rep)])
