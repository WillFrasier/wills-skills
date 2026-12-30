#!/usr/bin/env python3
"""Unseals the study and writes <study>/report.md, following PREREG.md. Run only after every finished session is graded.

Primary endpoint: your messages to an accepted result, paired within each twin pair (team minus solo).
A session you gave up on counts as worse than any accepted one.
"""
import json, math, os, statistics as st

from session import load

T90 = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895, 8: 1.860, 9: 1.833, 10: 1.812,
       11: 1.796, 12: 1.782, 13: 1.771, 14: 1.761}
ROPE = {"msgs": 1.0, "quality": 0.5}  # differences smaller than this don't matter (PREREG.md)


def sign_p(wins, losses):
    """Two-sided exact sign test, ties dropped."""
    n, k = wins + losses, min(wins, losses)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def interval(diffs):
    if len(diffs) < 2:
        return None
    m, sd = st.mean(diffs), st.stdev(diffs)
    h = T90.get(len(diffs) - 1, 1.645) * sd / math.sqrt(len(diffs))
    return m - h, m + h


def verdict(ci, rope):
    if not ci:
        return "too few pairs"
    lo, hi = ci
    if hi < -rope:
        return "team better (interval below the no-difference zone)"
    if lo > rope:
        return "solo better (interval above the no-difference zone)"
    if -rope <= lo and hi <= rope:
        return "no meaningful difference (interval inside the zone)"
    return "unclear: add pairs (interval crosses the zone's edge)"


def row(study, s, i):
    st_ = load(f"{study}/sealed/{s['code']}/state.json") or {}
    chat = load(f"{study}/public/{s['code']}/chat.json") or {}
    g = load(f"{study}/grades/{s['code']}.json") or {}
    deb = chat.get("debrief") or {}
    stars = g.get("stars", {})
    flags = g.get("flags", {})
    reply_useful = [v for k, v in stars.items() if k.startswith("reply_useful_")]
    decisions = [v for k, v in stars.items() if k.startswith("decision_")]
    tok = st_.get("tokens", {})
    hidden = st_.get("hidden", {})
    guess = {"solo": "S", "team": "T"}.get(deb.get("guess"))
    return {
        "order": i, "code": s["code"], "family": s["family"], "task": s["task"], "arm": s["arm"],
        "outcome": chat.get("status"), "msgs": sum(1 for m in chat.get("messages", []) if m["who"] == "you"),
        "where": len(chat.get("where", [])),
        "needless": sum(1 for k, v in flags.items() if v and k.startswith("needless_stop_")),
        "dumb": sum(1 for k, v in flags.items() if v and k.startswith("dumb_question_")),
        "questions": sum(t.get("questions", 0) for t in st_.get("turns", [])),
        "effort": deb.get("effort"), "guess": guess, "confidence": deb.get("confidence"),
        "guess_right": guess == s["arm"] if guess else None,
        "quality": stars.get("quality"), "proactivity": stars.get("proactivity"), "time": stars.get("time"),
        "reply_useful": round(st.mean(reply_useful), 2) if reply_useful else None,
        "decisions": round(st.mean(decisions), 2) if decisions else None,
        "hidden_score": hidden.get("score"), "hidden_done": hidden.get("done"),
        "guards_failed": [k for k, v in (hidden.get("checks") or {}).items() if not v and k.startswith("G")],
        "wall_min": round(sum(t.get("wall_s", 0) for t in st_.get("turns", [])) / 60, 1),
        "cost": round(st_.get("cost_cum", 0), 2),
        "tokens_k": round(sum(sum(v[k] for k in ("input", "cache_read", "cache_write", "output")) for v in tok.values()) / 1000),
        "graded": bool(g), "skill_commit": (st_.get("skills_tree") or st_.get("skill_commit") or "")[:10], "skill_dirty": st_.get("skill_dirty"),
        "worth_it": None,
    }


def note_lines(study, r):
    """Everything typed about one session: live notes, the finish note, reply comments and the grading note."""
    ns = load(f"{study}/public/{r['code']}/notes.json") or []
    deb = (load(f"{study}/public/{r['code']}/chat.json") or {}).get("debrief") or {}
    g = load(f"{study}/grades/{r['code']}.json") or {}
    tags = {}
    for n in ns:
        for t in n["tags"]:
            tags[t] = tags.get(t, 0) + 1
    one = lambda s: " ".join(s.split())
    o = [f"### {r['code']}: {'team' if r['arm'] == 'T' else 'solo'}, {r['task']}", ""]
    if tags:
        o.append("- Tags: " + ", ".join(f"{t} ×{c}" for t, c in sorted(tags.items())))
    o += [f"- Reply {n['turn']}{' (while working)' if n['busy'] else ''}: {', '.join(n['tags'])}{': ' if n['tags'] and n['text'] else ''}{one(n['text'])}"
          if n["turn"] else f"- Before starting: {', '.join(n['tags'])}{': ' if n['tags'] and n['text'] else ''}{one(n['text'])}" for n in ns]
    o += [f"- Comment on reply {t}: {one(c)}" for t, c in (g.get("comments") or {}).items() if c.strip()]
    o += [f"- {label}: {one(c)}" for label, c in (("On finishing", deb.get("note") or ""), ("On grading", g.get("note") or "")) if c.strip()]
    return o + ([""] if len(o) > 2 else ["- none", ""])


def primary_value(r, other):
    """Messages to accepted; a give-up ranks below any accept (it gets the worse of its count and other's + 1)."""
    if r["outcome"] == "accepted":
        return r["msgs"]
    return max(r["msgs"], (other["msgs"] if other else 0) + 1)


def paired(rows, f, lower_better=True):
    """team minus solo per family, plus sign-test wins for the team."""
    diffs, wins, losses = [], 0, 0
    for fam in sorted({r["family"] for r in rows}):
        pr = {r["arm"]: r for r in rows if r["family"] == fam}
        if set(pr) != {"S", "T"}:
            continue
        a, b = (f(pr["T"], pr["S"]), f(pr["S"], pr["T"]))
        if a is None or b is None:
            continue
        d = a - b
        diffs.append(d)
        better = d < 0 if lower_better else d > 0
        if d != 0:
            wins += better; losses += not better
    return diffs, wins, losses


def fmt(v):
    return "–" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))


def reveal(study, force=False):
    key = load(f"{study}/sealed/key.json")
    rows = [row(study, s, i) for i, s in enumerate(key["sessions"], 1)]
    ended = [r for r in rows if r["outcome"] in ("accepted", "gave_up")]
    ungraded = [r["code"] for r in ended if not r["graded"]]
    if ungraded and not force:
        raise SystemExit(f"grade these first (or --force): {', '.join(ungraded)}")
    out = ["# Blind study report", "", f"Plan sealed {key['created']}; {len(ended)} of {len(rows)} sessions ended. "
           "Analysis as pre-registered in test/blind/PREREG.md.", ""]
    guessed = [r for r in ended if r["guess_right"] is not None]
    acc = sum(r["guess_right"] for r in guessed) / len(guessed) if guessed else None
    blind_ok = acc is None or acc <= 0.8
    out += ["## Was it blind?", "",
            f"You guessed the arm right in {sum(r['guess_right'] for r in guessed)} of {len(guessed)} sessions"
            + (f" ({acc:.0%})." if acc is not None else "."),
            "Above 80% the star ratings are **not blind**, and only the measured numbers (messages, time, cost, hidden checks) count."
            if not blind_ok else "At or below 80%: the ratings count as blind.", ""]

    def section(title, rs):
        o = [f"## {title}", ""]
        d, w, l = paired(rs, primary_value)
        ci = interval(d)
        o += [f"**Primary: your messages to an accepted result** (team minus solo; negative = team needed fewer).",
              f"- Pairs: {len(d)}; differences: {d}",
              f"- Team needed fewer in {w}, more in {l}, ties {len(d) - w - l}; sign test p = {sign_p(w, l):.3f}",
              f"- Mean {fmt(st.mean(d)) if d else '–'}, 90% interval {('%.2f to %.2f' % ci) if ci else '–'}: {verdict(ci, ROPE['msgs'])}", ""]
        for name, f, lower in [("Implementation quality (stars)", lambda r, o_: r["quality"], False),
                               ("Mental effort (1-9)", lambda r, o_: r["effort"], True),
                               ("Where-are-you clicks", lambda r, o_: r["where"], True),
                               ("Needless stops", lambda r, o_: r["needless"], True),
                               ("Dumb questions", lambda r, o_: r["dumb"], True),
                               ("Hidden-check score", lambda r, o_: r["hidden_score"], False),
                               ("Wall minutes", lambda r, o_: r["wall_min"], True),
                               ("Cost ($)", lambda r, o_: r["cost"], True)]:
            d2, w2, l2 = paired(rs, f, lower)
            ci2 = interval(d2)
            extra = f"; {verdict(ci2, ROPE['quality'])}" if name.startswith("Implementation") else ""
            o.append(f"- {name}: mean team−solo {fmt(st.mean(d2)) if d2 else '–'}"
                     f" (90% {('%.2f to %.2f' % ci2) if ci2 else '–'}); team better in {w2}, worse in {l2}{extra}")
        return o + [""]

    out += section("All pairs", ended)
    confident = {r["family"] for r in ended if r["guess_right"] and (r["confidence"] or 0) >= 80}
    out += section("Sensitivity: pairs where you didn't confidently guess right", [r for r in ended if r["family"] not in confident])
    out += ["## Your notes (descriptive only, not tested)", ""]
    for r in ended:
        out += note_lines(study, r)
    out += ["## Gate failures (pass/fail, not averaged)", ""]
    gate = [f"- {r['code']} ({r['arm']}, {r['task']}): guards failed {', '.join(r['guards_failed'])}" for r in ended if r["guards_failed"]]
    out += (gate or ["- none"]) + [""]
    cols = ["order", "code", "family", "task", "arm", "outcome", "msgs", "where", "needless", "dumb", "questions", "effort",
            "guess", "confidence", "quality", "proactivity", "time", "reply_useful", "decisions", "hidden_score",
            "wall_min", "cost", "tokens_k"]
    out += ["## Every session", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(fmt(r[c]) for c in cols) + " |" for r in rows]
    commits = {(r["skill_commit"], r["skill_dirty"]) for r in ended}
    used = ", ".join(str(c) + (" (dirty)" if d else "") for c, d in commits) or "–"
    out += ["", f"Skill version(s) used: {used}"
            + (" — **more than one: pairs are not all comparable**" if len(commits) > 1 else "")]
    out += ["", "Now that you can see time and cost: was each session worth it? Add a line per session below.", ""]
    open(f"{study}/report.md", "w").write("\n".join(out) + "\n")
    print("\n".join(out))
    print(f"\nwritten: {study}/report.md")
