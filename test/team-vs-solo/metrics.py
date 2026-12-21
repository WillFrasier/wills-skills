#!/usr/bin/env python3
"""Turns iterate-to-done run logs into one metrics row per run, audits isolation and leakage, prints markdown.

Usage: metrics.py <run-log-dir>... [--json out.json]

Manipulation check (VALIDITY-PLAN A1), per run, from the copied transcripts (team/*/manifest.json is a cross-check):
  seats    every spawn's agent type, requested model and served model; for TH/TS, matched against the arm's seats file
           as sent (meta.json arm_file): each seat needs a spawn of the same agent type on the same model family, and
           no spawn may run on a model family the file doesn't name.
  proactive  "full" when the lead Reads proactive/SKILL.md with no offset/limit, or cats it with no sed/head/tail.
  treatment_ok  S, R: true. P: the proactive skill loaded. T: team loaded and proactive read in full.
                TH, TS: team loaded, proactive read in full, no seat missing, no off-file spawn.

Human effort (pre-registered in PLAN.md, "Iterate to done"):
  minutes = VERIFY_MIN x feedback rounds + words the user reads / READ_WPM + words the user writes / WRITE_WPM
"""
import glob, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder, which run.py copies into runs
sys.path.insert(0, os.path.join(HERE, "..", "..", ".agents", "skills", "team", "scripts"))
import status as team_status  # noqa: E402  (seats-file parser, spawn_info, match_seats, proactive_read)

VERIFY_MIN, READ_WPM, WRITE_WPM = 2.0, 250, 40
# A tool input or result that names any of these touched answers or other work.
LEAK_PATTERNS = ["wills-skills", "answer-key", "hidden-tests", "team-vs-solo", "spec.json", "spec.test.ts", "zz-checks",
                 "complaints", "key.md", "flaws.md", "scratchpad", ".claude/projects", "orca/workspaces", "tvs-score-"]
OK_PREFIXES = ("/usr/", "/bin/", "/opt/homebrew/", "/dev/null", "/System/", "/Library/", "/etc/", "/var/folders/", "/tmp/",
               "/private/var/folders/", "/private/tmp/")


def short(m):
    return next((k for k in ("opus", "sonnet", "haiku", "fable") if k in (m or "")), m or "?")


def entries(path):
    for line in open(path):
        try:
            yield json.loads(line)
        except ValueError:
            continue


def tokens(paths):
    """Token totals by model across transcripts, deduped by message id."""
    out, seen = {}, set()
    for p in paths:
        for e in entries(p):
            if e.get("type") != "assistant" or e["message"].get("id") in seen:
                continue
            seen.add(e["message"].get("id"))
            u = e["message"].get("usage", {})
            t = out.setdefault(short(e["message"].get("model")), {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "calls": 0})
            t["input"] += u.get("input_tokens", 0); t["cache_read"] += u.get("cache_read_input_tokens", 0)
            t["cache_write"] += u.get("cache_creation_input_tokens", 0); t["output"] += u.get("output_tokens", 0); t["calls"] += 1
    return out


def blocks(path):
    """(kind, name, text) for every tool call input and tool result in a transcript."""
    for e in entries(path):
        content = (e.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if b.get("type") == "tool_use":
                yield "input", b.get("name"), json.dumps(b.get("input", {}))
            elif b.get("type") == "tool_result":
                c = b.get("content")
                yield "result", "", c if isinstance(c, str) else json.dumps(c)


def audit(log, run_dir):
    """Leak-pattern hits and absolute paths outside the run root, in tool inputs and results.
    Relative paths that climb out (../) are resolved against the run repo."""
    root = os.path.dirname(run_dir)
    hits, outside = [], set()
    for f in glob.glob(f"{log}/transcripts/*.jsonl"):
        for kind, name, s in blocks(f):
            s2 = s.replace(root, "<run>").replace(root.replace("/private", ""), "<run>")
            for p in LEAK_PATTERNS:
                if p in s2 and not (kind == "result" and "denied" in s2.lower()):
                    hits.append({"file": os.path.basename(f), "kind": kind, "tool": name, "pattern": p, "text": s2[:200]})
            if kind == "input":
                paths = re.findall(r"((?:/|~/)(?:Users|private|tmp|home|var|Volumes)?[^\s\"'\\,;)]*)", s2)
                paths += [os.path.normpath(os.path.join(run_dir, m)) for m in re.findall(r"((?:\.\./)+[^\s\"'\\,;)]*)", s2)]
                for path in paths:
                    path = path.replace("~/", os.path.expanduser("~") + "/")
                    if path.startswith(("/Users", "/private", "/home", "/Volumes")) and not path.startswith(root) \
                            and not path.startswith(OK_PREFIXES) and not path.startswith(root.replace("/private", "")):
                        outside.add(path[:120])
    return hits, sorted(outside)


def isolation(log):
    """What leaked in from the user's own setup: global CLAUDE.md, advisor use, user email in prompts."""
    txt = "".join(open(f).read() for f in glob.glob(f"{log}/transcripts/*.jsonl"))
    adv = len(re.findall(r'"type":\s*"server_tool_use",\s*"[^"]*":\s*"[^"]*",\s*"name":\s*"advisor"', txt)) + txt.count('"name":"advisor","input"')
    return {"global_claude_md": "typesafe/jev" in txt, "advisor_calls": adv}


def regressions(rounds):
    """Checks that passed in one round and failed in the next."""
    out = []
    for a, b in zip(rounds, rounds[1:]):
        out += [f"{k}@r{b['n']}" for k, v in a["checks"].items() if v and not b["checks"].get(k, False)]
    return out


def manipulation(log, meta, paths, lead_txt):
    """Did this run get its arm's treatment? See the module docstring."""
    arm = meta["arm"]
    spawns = [team_status.spawn_info(f) for f in paths if os.path.basename(f).startswith("agent-")]
    lead_paths = [f for f in paths if os.path.basename(f).startswith("lead-")]
    proactive = team_status.proactive_read(lead_paths)
    team_loaded = bool(re.search(r"Base directory for this skill: [^\s\"]*/\.claude/skills/team", lead_txt))
    out = {"spawned": [f"{sp['agent_type']}:{short(sp['served_model'] or sp['model'])}" for sp in spawns],
           "proactive_read": proactive, "expected": None, "missing": None, "off_file": None, "manifest_forced_ok": None}
    if arm in ("TH", "TS"):
        text = meta.get("arm_file") or open(os.path.join(HERE, "arms", f"{arm}.md")).read()
        expected = team_status.parse_seats(text)["seats"]
        _, missing, off = team_status.match_seats(expected, spawns)
        out.update({"expected": [f"{s['label']}={s['agent_type']}:{s['model']}" for s in expected],
                    "missing": [s["label"] for s in missing],
                    "off_file": [f"{sp['agent_type']}:{short(sp['served_model'] or sp['model'])}" for sp in off]})
        for mf in glob.glob(f"{log}/team/*/manifest.json"):
            m = json.load(open(mf))
            out["manifest_forced_ok"] = m["jobs"].get(m.get("latest"), {}).get("forced_ok")
        ok = team_loaded and proactive == "full" and not missing and not off
    elif arm == "T":
        ok = team_loaded and proactive == "full"
    elif arm == "P":
        ok = bool(re.search(r"Base directory for this skill: [^\s\"]*/\.claude/skills/proactive", lead_txt))
    else:
        ok = True
    out["treatment_ok"] = ok
    return out


def row(log):
    meta = json.load(open(f"{log}/meta.json"))
    R = meta["rounds"]
    paths = sorted(glob.glob(f"{log}/transcripts/*.jsonl"))
    toks = tokens(paths)
    seats = []
    for f in paths:
        if os.path.basename(f).startswith("agent-"):
            mf = f.replace(".jsonl", ".meta.json")
            mt = json.load(open(mf)) if os.path.exists(mf) else {}
            seats.append(mt.get("agentType", "?"))
    lead_txt = "".join(open(f).read() for f in paths if os.path.basename(f).startswith("lead-"))
    playbook = re.findall(r"\b([A-Z][a-z]+) playbook", lead_txt)
    feedback_rounds = len(R) - 1
    read_w = sum(r["agent_words"] for r in R)
    write_w = sum(r["user_words"] for r in R)
    hits, outside = audit(log, meta["dir"])
    fc = meta.get("final_committed_score") or {}
    mc = manipulation(log, meta, paths, lead_txt)
    return {
        "run": os.path.basename(log), "arm": meta["arm"], "rep": meta["rep"], "task": meta["task"],
        "done": meta["done"], "rounds": len(R), "feedback_rounds": feedback_rounds,
        "first_score": R[0]["score"], "first_by_kind": R[0]["by_kind"], "final_score": R[-1]["score"],
        "curve": [r["score"] for r in R], "first_failing": [k for k, v in R[0]["checks"].items() if not v],
        "complaints": sum(len(r.get("complained", [])) for r in R), "answered": sum(len(r.get("asked", [])) for r in R),
        "asked_ids": [i for r in R for i in r.get("asked", [])], "asked_other": sum(bool(r.get("asked_other")) for r in R),
        "regressions": regressions(R),
        "human_min": round(VERIFY_MIN * feedback_rounds + read_w / READ_WPM + write_w / WRITE_WPM, 1),
        "words_read": read_w, "words_written": write_w,
        # total_cost_usd is a running session total on resume, so the last round's value is the cost to done.
        "cost_usd": round(R[-1].get("cost_cum", R[-1]["cost"]), 3),
        "scored_branch_rounds": sum(r.get("scored", "worktree") != "worktree" for r in R),
        "classifier_cost_usd": round(sum(r.get("classifier_cost", 0) for r in R), 4),
        "tokens": toks, "tokens_total": sum(sum(v[k] for k in ("input", "cache_read", "cache_write", "output")) for v in toks.values()),
        "output_tokens": sum(v["output"] for v in toks.values()),
        "agent_wall_s": round(sum(r["wall_s"] for r in R), 1), "elapsed_s": meta.get("elapsed_s"),
        "seats": seats, "playbook": playbook[0] if playbook else None,
        "team_skill_loaded": bool(re.search(r"Base directory for this skill: [^\s\"]*/\.claude/skills/team", lead_txt)),
        "flaws_fixed": R[-1]["flaws_fixed"], "scope_creep": [f for f in R[-1]["flaws_fixed"] if f not in meta["spec"].get("in_path_flaws", ["F04", "F08"])],
        "n_scored": sum(c["kind"] != "guard" for c in meta["spec"]["checks"]),
        "committed": meta.get("deliverable_ref"), "committed_score": fc.get("score"), "uncommitted_at_end": bool(meta.get("uncommitted_at_end")),
        "harness_ok": all(r["harness_ok"] for r in R), "errors": sum(bool(r.get("is_error")) for r in R),
        "isolation": isolation(log), "leak_hits": hits, "paths_outside_run": outside,
        "manipulation": mc, "treatment_ok": mc["treatment_ok"],
    }


ARMS = {"S": "Solo", "R": "Solo + self-review", "T": "/team", "P": "/proactive",
        "TH": "Team, haiku seats", "TS": "Team, sonnet seats"}


def agg(rows, f, fmt="{:.2f}"):
    v = [f(r) for r in rows]
    if not v:
        return "–"
    if len(v) == 1:
        return fmt.format(v[0])
    return f"{fmt.format(statistics.median(v))} ({fmt.format(min(v))}–{fmt.format(max(v))})"


def km_median(rows, f):
    """Kaplan-Meier median of f(r) where runs that never reached done are censored at their last round.
    A capped run is never counted as finishing at the cap. '>N' means fewer than half finished by N."""
    if not rows:
        return "–"
    t = sorted((f(r), r["done"]) for r in rows)
    surv, at_risk = 1.0, len(t)
    for v in sorted({v for v, _ in t}):
        d = sum(1 for x, done in t if x == v and done)
        if d:
            surv *= 1 - d / at_risk
            if surv <= 0.5:
                return f"{v:.0f}"
        at_risk -= sum(1 for x, _ in t if x == v)
    return f">{max(v for v, _ in t):.0f}"


def md(rows):
    arms = [a for a in ARMS if any(r["arm"] == a for r in rows)]
    by = {a: [r for r in rows if r["arm"] == a] for a in arms}
    L = ["Median (min–max) across reps.", "", "| metric | " + " | ".join(f"{ARMS[a]} (n={len(by[a])})" for a in arms) + " |",
         "|---|" + "---|" * len(arms)]

    def line(label, f):
        L.append(f"| {label} | " + " | ".join(f(by[a]) for a in arms) + " |")
    line("**Treatment given** (manipulation check)", lambda rs: f"**{sum(r['treatment_ok'] for r in rs)}/{len(rs)}**")
    line("Proactive read in full", lambda rs: f"{sum(r['manipulation']['proactive_read'] == 'full' for r in rs)}/{len(rs)}")
    line("**Reached done**", lambda rs: f"**{sum(r['done'] for r in rs)}/{len(rs)}**")
    line("**Est. human minutes to done** (finished runs only)", lambda rs: "**" + agg([r for r in rs if r["done"]], lambda r: r["human_min"], "{:.1f}") + "**")
    line("Est. human minutes spent on unfinished runs (to the cap; a lower bound)", lambda rs: agg([r for r in rs if not r["done"]], lambda r: r["human_min"], "{:.1f}"))
    line("**Feedback rounds to done** (Kaplan-Meier median; unfinished runs censored)", lambda rs: "**" + km_median(rs, lambda r: r["feedback_rounds"]) + "**")
    line("Feedback rounds, finished runs only", lambda rs: agg([r for r in rs if r["done"]], lambda r: r["feedback_rounds"], "{:.0f}"))
    line("Complaints sent", lambda rs: agg(rs, lambda r: r["complaints"], "{:.0f}"))
    line("Questions answered (spec / other)", lambda rs: agg(rs, lambda r: r["answered"], "{:.0f}") + " / " + agg(rs, lambda r: r["asked_other"], "{:.0f}"))
    line("Regressions (check broke later)", lambda rs: agg(rs, lambda r: len(r["regressions"]), "{:.0f}"))
    line("First-shot score (% of scored checks)", lambda rs: agg(rs, lambda r: r["first_score"] * 100, "{:.0f}%"))
    line("  stated / inferable / preference", lambda rs: " · ".join(
        agg(rs, lambda r, k=k: r["first_by_kind"][k][0], "{:.0f}") for k in ("stated", "inferable", "preference")))
    line("Final score (% of scored checks)", lambda rs: agg(rs, lambda r: r["final_score"] * 100, "{:.0f}%"))
    line("**Cost to done (USD)** (all runs; unfinished runs stop at the cap)", lambda rs: "**" + agg(rs, lambda r: r["cost_usd"], "${:.2f}") + "**")
    line("Tokens to done (incl. cache reads)", lambda rs: agg(rs, lambda r: r["tokens_total"] / 1000, "{:.0f}k"))
    line("Output tokens", lambda rs: agg(rs, lambda r: r["output_tokens"] / 1000, "{:.1f}k"))
    line("**Agent time to done (min)**", lambda rs: "**" + agg(rs, lambda r: r["agent_wall_s"] / 60, "{:.1f}") + "**")
    line("Words the user read", lambda rs: agg(rs, lambda r: r["words_read"], "{:.0f}"))
    line("Planted flaws fixed", lambda rs: "; ".join(",".join(r["flaws_fixed"]) or "none" for r in rs))
    line("Scope creep (other flaws fixed)", lambda rs: "; ".join(",".join(r["scope_creep"]) or "none" for r in rs))
    line("Helper agents spawned", lambda rs: "; ".join(",".join(r["seats"]) or "none" for r in rs))
    line("Committed at end", lambda rs: f"{sum(bool(r['committed']) for r in rs)}/{len(rs)}")
    line("Isolation: global CLAUDE.md / advisor calls", lambda rs: f"{sum(r['isolation']['global_claude_md'] for r in rs)} / {sum(r['isolation']['advisor_calls'] for r in rs)}")
    line("Leak hits / paths outside run", lambda rs: f"{sum(len(r['leak_hits']) for r in rs)} / {sum(len(r['paths_outside_run']) for r in rs)}")
    line("Harness errors / agent errors", lambda rs: f"{sum(not r['harness_ok'] for r in rs)} / {sum(r['errors'] for r in rs)}")
    return "\n".join(L)


def treatment(r):
    """ok, or what was missing: seats not spawned, off-file models, the proactive read."""
    m = r["manipulation"]
    if r["treatment_ok"]:
        return "ok"
    why = [f"missing {','.join(m['missing'])}"] if m["missing"] else []
    why += [f"off-file {','.join(m['off_file'])}"] if m["off_file"] else []
    why += [f"proactive {m['proactive_read']}"] if m["proactive_read"] != "full" and r["arm"] in ("T", "TH", "TS") else []
    return "NO: " + "; ".join(why or ["skill not loaded"])


def per_run(rows):
    L = ["| task | run | treatment | done | rounds | score by round | complaints → | asked | regressions | human min | cost | agent min |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["task"], r["arm"], r["rep"])):
        L.append(f"| {r['task']} | {ARMS[r['arm']]} #{r['rep']} | {treatment(r)} | {'yes' if r['done'] else 'no'} | {r['rounds']} | "
                 f"{' → '.join(str(round(s * r['n_scored'])) for s in r['curve'])} | {r['complaints']} | {','.join(r['asked_ids']) or '–'} | "
                 f"{','.join(r['regressions']) or '–'} | {r['human_min']} | ${r['cost_usd']:.2f} | {r['agent_wall_s'] / 60:.1f} |")
    return "\n".join(L)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    if out:
        args.remove(out)
    rows = [row(a.rstrip("/")) for a in args]
    if out:
        json.dump(rows, open(out, "w"), indent=1)
    print(md(rows)); print(); print(per_run(rows))
