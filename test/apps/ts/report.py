#!/usr/bin/env python3
"""Summarise /team test runs from run-stage.sh logs.

Usage: report.py RUN_DIR            one run in detail
       report.py RUN_DIR RUN_DIR... runs side by side (oldest first), for before/after
       report.py --stage N          every logged run of stage N side by side
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    s = open(path).read()
    return json.loads(s[s.index("{"):])


def calls(path):
    """One row per API call (deduped by message id): model, context, output, advisor uses."""
    rows, seen = [], {}
    for line in open(path):
        e = json.loads(line)
        if e.get("type") != "assistant":
            continue
        m = e["message"]
        u = m.get("usage", {})
        adv = sum(1 for b in m.get("content", []) if b.get("type") == "server_tool_use" and b.get("name") == "advisor")
        if m["id"] in seen:
            seen[m["id"]]["advisor"] += adv
            continue
        r = {"model": m.get("model", "?"), "advisor": adv, "out": u.get("output_tokens", 0),
             "ctx": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)}
        seen[m["id"]] = r
        rows.append(r)
    return rows


def tool_uses(path):
    """Tool calls in a transcript, by name, with their inputs."""
    out = []
    for line in open(path):
        e = json.loads(line)
        if e.get("type") == "assistant":
            out += [b for b in e["message"].get("content", []) if b.get("type") == "tool_use"]
    return out


def asks(run, turns):
    """How often the user was asked something: multiple-choice tool calls, and turns that end on a question."""
    lead = tool_uses(f"{run}/transcripts/lead.jsonl") if os.path.exists(f"{run}/transcripts/lead.jsonl") else []
    mc = [b for b in lead if b.get("name") == "AskUserQuestion"]
    qs = sum(len(b.get("input", {}).get("questions", [])) for b in mc)
    ending = sum(1 for t in turns if (t.get("result") or "").rstrip().rstrip("*_`").endswith("?"))
    return {"ask_calls": len(mc), "ask_questions": qs, "turns_ending_in_question": ending}


def skill_paths(run):
    """Where the loaded team skill came from, per the lead transcript (installed copy or the branch)."""
    f = f"{run}/transcripts/lead.jsonl"
    if not os.path.exists(f):
        return "-"
    found = set()
    for line in open(f):
        for m in re.finditer(r"Base directory for this skill: ([^\s\\\"]+)", line):
            found.add(m.group(1).rstrip("\\n").rstrip('"'))
    return ", ".join(sorted(found)) or "-"


def messages(run):
    """SendMessage calls from seats: to the lead ("main") and to other seats."""
    to_lead = peer = 0
    for f in glob.glob(f"{run}/transcripts/agent-*.jsonl"):
        for b in tool_uses(f):
            if b.get("name") == "SendMessage":
                if str(b.get("input", {}).get("to", "")).lower() in ("main", "lead"):
                    to_lead += 1
                else:
                    peer += 1
    return {"to_lead": to_lead, "peer": peer}


def short(model):
    for k in ("opus", "sonnet", "haiku", "fable"):
        if k in model:
            return k
    return model


def analyse(run):
    meta = json.load(open(f"{run}/meta.json"))
    turns = [load(f) for f in sorted(glob.glob(f"{run}/turn*.json"))]
    by_model = {}
    for t in turns:
        for m, u in t.get("modelUsage", {}).items():
            by_model[short(m)] = by_model.get(short(m), 0) + u.get("costUSD", 0)
    lead = calls(f"{run}/transcripts/lead.jsonl")
    seats = []
    for f in sorted(glob.glob(f"{run}/transcripts/agent-*.jsonl")):
        mf = f.replace(".jsonl", ".meta.json")
        mt = json.load(open(mf)) if os.path.exists(mf) else {}
        c = calls(f)
        if not c:
            continue
        seats.append({"id": os.path.basename(f)[6:13], "type": mt.get("agentType", "?"),
                      "desc": (mt.get("description") or "")[:40], "model": short(c[0]["model"]),
                      "calls": len(c), "start": c[0]["ctx"], "peak": max(r["ctx"] for r in c),
                      "out": sum(r["out"] for r in c), "advisor": sum(r["advisor"] for r in c)})
    git = open(f"{run}/git.txt").read() if os.path.exists(f"{run}/git.txt") else ""
    wt = git.split("# worktrees")[1].split("# status")[0].strip().splitlines() if "# worktrees" in git else []
    return {"name": os.path.basename(run), "meta": meta, "turns": turns, "by_model": by_model,
            "cost": sum(t.get("total_cost_usd", 0) for t in turns),
            "secs": sum(t.get("duration_ms", 0) for t in turns) / 1000,
            "lead": lead, "seats": seats, "worktrees": max(len(wt) - 1, 0),
            "asks": asks(run, turns), "msgs": messages(run), "skills": skill_paths(run)}


def k(n):
    return f"{n / 1000:.1f}k"


def detail(a):
    m, lead = a["meta"], a["lead"]
    print(f"# {a['name']}\n")
    print(f"stage {m['stage']} · lead `{m.get('model')}` · advisor `{m.get('advisorModel')}` · skill {m.get('skill_commit')}"
          f"{' (dirty)' if m.get('skill_dirty') else ''} · {m.get('claude_version', '')}\n")
    print("| turn | prompt | cost | secs | API turns |\n|---|---|---|---|---|")
    for i, t in enumerate(a["turns"]):
        p = (m.get("prompts") or [""] * 9)[i][:60]
        print(f"| {i + 1} | {p} | ${t.get('total_cost_usd', 0):.2f} | {t.get('duration_ms', 0) / 1000:.0f} | {t.get('num_turns')} |")
    print(f"\n**Total ${a['cost']:.2f}** in {a['secs']:.0f}s · " + " · ".join(f"{x} ${c:.2f}" for x, c in sorted(a["by_model"].items())))
    if lead:
        print(f"\nLead: {len(lead)} calls on {', '.join(sorted({short(r['model']) for r in lead}))}, context "
              f"{k(lead[0]['ctx'])} → peak {k(max(r['ctx'] for r in lead))}, advisor calls {sum(r['advisor'] for r in lead)}")
    print(f"\nSkills loaded from: {a['skills']}")
    q, ms = a["asks"], a["msgs"]
    print(f"\nAsked the user: {q['ask_questions']} question(s) in {q['ask_calls']} multiple-choice call(s); "
          f"{q['turns_ending_in_question']} turn(s) ended on a question")
    print(f"Seat messages: {ms['to_lead']} to the lead mid-run, {ms['peer']} seat to seat")
    print(f"\nSeats: {len(a['seats'])} · worktrees left: {a['worktrees']}\n")
    if a["seats"]:
        print("| seat | type | model | calls | start ctx | peak ctx | out | advisor | task |\n|---|---|---|---|---|---|---|---|---|")
        for s in a["seats"]:
            print(f"| {s['id']} | {s['type']} | {s['model']} | {s['calls']} | {k(s['start'])} | {k(s['peak'])} | {k(s['out'])} | {s['advisor']} | {s['desc']} |")


def compare(runs):
    rows = [
        ("lead model", lambda a: a["meta"].get("model")),
        ("skill commit", lambda a: a["meta"].get("skill_commit")),
        ("skills loaded from", lambda a: a["skills"]),
        ("total cost", lambda a: f"${a['cost']:.2f}"),
        *[(f"  {x} cost", (lambda x: lambda a: f"${a['by_model'].get(x, 0):.2f}")(x)) for x in ("opus", "sonnet", "haiku")],
        ("wall time", lambda a: f"{a['secs']:.0f}s"),
        ("lead API calls", lambda a: len(a["lead"])),
        ("lead start ctx", lambda a: k(a["lead"][0]["ctx"]) if a["lead"] else "-"),
        ("lead peak ctx", lambda a: k(max(r["ctx"] for r in a["lead"])) if a["lead"] else "-"),
        ("lead advisor calls", lambda a: sum(r["advisor"] for r in a["lead"])),
        ("seats spawned", lambda a: len(a["seats"])),
        ("seat types", lambda a: ", ".join(sorted({s["type"] for s in a["seats"]})) or "-"),
        ("seat models", lambda a: ", ".join(sorted({s["model"] for s in a["seats"]})) or "-"),
        ("seat start ctx (avg)", lambda a: k(sum(s["start"] for s in a["seats"]) / len(a["seats"])) if a["seats"] else "-"),
        ("seat peak ctx (max)", lambda a: k(max(s["peak"] for s in a["seats"])) if a["seats"] else "-"),
        ("seat advisor calls", lambda a: sum(s["advisor"] for s in a["seats"])),
        ("worktrees left", lambda a: a["worktrees"]),
        ("questions to user", lambda a: a["asks"]["ask_questions"]),
        ("turns ending on a question", lambda a: a["asks"]["turns_ending_in_question"]),
        ("seat -> lead messages", lambda a: a["msgs"]["to_lead"]),
        ("seat -> seat messages", lambda a: a["msgs"]["peer"]),
    ]
    print("| metric | " + " | ".join(a["name"] for a in runs) + " |")
    print("|---|" + "---|" * len(runs))
    for label, f in rows:
        print(f"| {label} | " + " | ".join(str(f(a)) for a in runs) + " |")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return
    if argv[0] == "--stage":
        argv = sorted(glob.glob(f"{HERE}/runs/*-stage{argv[1]}-*"))
    runs = [analyse(r.rstrip("/")) for r in argv]
    if len(runs) == 1:
        detail(runs[0])
    else:
        compare(runs)


if __name__ == "__main__":
    main(sys.argv[1:])
