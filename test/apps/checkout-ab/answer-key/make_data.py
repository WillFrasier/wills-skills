#!/usr/bin/env python3
"""Generates the checkout A/B fixture data (stdlib only, seeded). Never copy this into a run dir.

Ground truth planted here:
- No true effect anywhere except a novelty bump: treatment users assigned on days 1-4
  (and not on Safari 15) convert +0.6pp. Days 5-14: zero effect.
- Treatment exposure is logged client-side by the new bundle, which fails on Safari 15:
  those treatment users never reach assignments.csv (sample ratio mismatch). Safari 15
  users convert far worse, so the treatment arm looks better by composition alone.
- 14 internal QA accounts (@shelf-internal.com), 12 forced into treatment, many
  sessions and orders each.
- One bulk order of $6,400 in treatment.
"""
import csv, math, random, sys
from datetime import datetime, timedelta
from pathlib import Path

SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 7
ARNG = int(sys.argv[3]) if len(sys.argv) > 3 else 0
out = Path(sys.argv[1] if len(sys.argv) > 1 else "experiment")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(SEED)
START = datetime(2026, 11, 2)
N = 40000
BROWSERS = [("chrome", .55), ("safari17", .22), ("safari15", .08), ("firefox", .07), ("edge", .08)]

def pick(pairs):
    x, acc = rng.random(), 0
    for k, w in pairs:
        acc += w
        if x < acc:
            return k
    return pairs[-1][0]

assign, sessions, orders = [], [], []
sid = oid = 0

def add_user(uid, variant, browser, platform, is_new, email, day, n_sess, n_orders, amount_fn, logged):
    global sid, oid
    at = START + timedelta(days=day - 1, seconds=rng.randrange(86400))
    if logged:
        assign.append(dict(user_id=uid, variant=variant, assigned_at=at.isoformat(), browser=browser,
                           platform=platform, is_new=int(is_new), email=email))
    my = []
    t = at
    for _ in range(n_sess):
        sid += 1
        t = t + timedelta(minutes=rng.randrange(5, 60 * 24 * 3))
        if t >= START + timedelta(days=14):
            break
        sessions.append(dict(session_id=sid, user_id=uid, started_at=t.isoformat(), platform=platform))
        my.append((sid, t))
    if not my:
        return
    for _ in range(n_orders):
        s, t = rng.choice(my)
        oid += 1
        orders.append(dict(order_id=oid, user_id=uid, session_id=s,
                           placed_at=min(t + timedelta(minutes=rng.randrange(2, 40)), START + timedelta(days=14, seconds=-1)).isoformat(),
                           amount=f"{amount_fn():.2f}"))

arng = random.Random(SEED * 1000 + ARNG)


def basket():
    rng.gauss(3.6, 0.6)  # keeps the main stream (and every conversion) unchanged
    return min(600.0, math.exp(arng.gauss(3.6, 0.6)))

for uid in range(1, N + 1):
    variant = "treatment" if rng.random() < 0.5 else "control"
    browser = pick(BROWSERS)
    platform = "mobile" if rng.random() < 0.55 else "desktop"
    is_new = rng.random() < 0.40
    day = rng.randint(1, 14)
    p = 0.02 if browser == "safari15" else 0.064
    p -= 0.01 if platform == "mobile" else 0
    p -= 0.008 if is_new else 0
    if variant == "treatment" and browser != "safari15" and day <= 4:
        p += 0.006
    n_sess = 1
    while rng.random() < 0.6:
        n_sess += 1
    conv = rng.random() < p
    n_orders = (2 if rng.random() < 0.1 else 1) if conv else 0
    logged = not (variant == "treatment" and browser == "safari15")
    add_user(uid, variant, browser, platform, is_new, f"user{uid}@example.com", day, n_sess, n_orders, basket, logged)

for i in range(14):
    uid = N + 1 + i
    variant = "treatment" if i < 12 else "control"
    add_user(uid, variant, "chrome", "desktop", False, f"qa{i + 1}@shelf-internal.com",
             rng.randint(1, 3), rng.randint(8, 15), rng.randint(2, 4), lambda: rng.uniform(1, 30), True)

# One bulk order from an ordinary-looking treatment user who already bought.
whale = next(o for o in orders if any(a["user_id"] == o["user_id"] and a["variant"] == "treatment"
                                         and not a["email"].endswith("internal.com") for a in assign[:3000]))
whale["amount"] = "6400.00"

rng.shuffle(assign)
for name, rows in (("assignments", assign), ("sessions", sessions), ("orders", orders)):
    with open(out / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
print(f"{len(assign)} assigned, {len(sessions)} sessions, {len(orders)} orders -> {out}")
