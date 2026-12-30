#!/usr/bin/env python3
"""Runs one arm across many tasks in a seeded, interleaved order (each rep visits every task once, shuffled),
so time-of-day drift doesn't line up with tasks.

Stops the whole batch at the first run with a harness error, an agent error or no rounds, and once the summed
cost reaches --cap (USD), so a broken setup can't burn the budget.

Usage: schedule.py --tasks h01,h02,... --arm S --reps N [--rounds N] [--seed S] [--cap USD] [--dry]
"""
import glob, json, os, random, subprocess, sys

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
cap, spent = float(opt("--cap", "inf")), 0.0
if "--dry" not in a:
    for t, rep in order:
        subprocess.run([sys.executable, f"{HERE}/run.py", t, arm, "--rep", str(rep), *extra])
        logs = sorted(glob.glob(f"{HERE}/runs/*-{t}-{arm}{rep}/meta.json"))
        m = json.load(open(logs[-1])) if logs else {}
        R = m.get("rounds") or []
        spent += sum(r.get("cost", 0) + r.get("classifier_cost", 0) for r in R)
        why = ("no log" if not logs else "no rounds" if not R else "harness error" if m.get("harness_error")
               else "agent error" if any(r.get("is_error") for r in R) else None)
        print(f"  {t}#{rep}: ${spent:.2f} spent so far" + (f", STOP: {why}" if why else ""), flush=True)
        if why or spent >= cap:
            sys.exit(f"batch stopped after {t}#{rep}: {why or f'cap ${cap:.2f} reached'}")
