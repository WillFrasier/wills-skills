#!/usr/bin/env python3
"""Draw a team's seat timeline, wall time and cost from roster.md and log.md.

Usage: status.py <team folder> [--all] [--width N] [--record <task id>] [--manifest] [--export-seats]

By default the view covers the latest job (the newest TASK or ASK in the log),
from its first event to its last, or to now while a seat is still working.
--all covers the team's whole history.

Reads event lines from log.md (written by log.py) in the form
  <ISO-8601 UTC time> | <seat> | <event> | <job> | <note>
where event is plan (the lead opened the job), start or answer (the seat is
working), or done, question, blocked (the seat stopped). A done line from the
seat "team" or "lead" closes every seat still open on that job. Times later
than now are clamped to now.

Cost is estimated at list price from the session transcripts Claude Code keeps
under ~/.claude/projects/, for every model call inside the window.

--record <task id> adds that cost to the proactive skill's spend ledger (via its
scripts/spend.py, installed beside this skill) unless the task is already in it,
then prints today's total, which the lead checks against the day cap.

--manifest writes <team folder>/manifest.json for the latest job (or the one
--job "TASK <n>" names): each seat in
roster.md with what actually spawned for it (agent type, model and effort from
the subagent's .meta.json, the served model from its transcript), its tokens
and cost, spawns with no roster row, whether the lead read proactive's SKILL.md
in full this turn, questions logged to the user, and, when roster.md has a
`forced: <seats file>` line, the file's seats and any it is missing, and the
counts from expectations/task-<n>.md (build, ask, skip; met, unmet, unchecked),
the arm file's disabled playbooks and personas (roster.md `arm:` line), and the
playbook the shape question routed to when a simpler one ran instead.
One entry per job; a rerun replaces that job's entry. Each seat records its base
tier, signal ids, the tier scripts/tier.py computes from them, whether the row's
model and effort match it (`tier_ok`), and `choice_source` (signals, forced, or
unrecorded for rows without a base tier).

--export-seats prints roster.md as a seats file for `--seats` (playbook line plus
| label | persona | agent type | model | effort | purpose |), so the team the skill
chose can be rerun as a fixed arm.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WORK, WAIT, IDLE = "█", "░", " "
WORKING = {"start", "answer"}
STOPPED = {"done", "question", "blocked"}
GROUP = {"team", "lead"}
UNUSED_AFTER = 10

# $ per million tokens: input, output, cache read, cache write 5m, cache write 1h.
# Fitted to Claude Code's own list-price costUSD; within about 1% on logged runs.
PRICES = {
    "opus": (4, 20, 0.2, 4.8, 8),
    "sonnet": (2, 10, 0.1, 2.4, 4),
    "haiku": (0.1, 0.5, 0.012, 0.125, 0.2),
}


def parse_time(s):
    return datetime.fromisoformat(s.strip().replace("Z", "+00:00"))


ROSTER_COLS = ["label", "persona", "agent type", "base", "signals", "model", "effort", "spec", "agent id",
               "worktree", "status", "jobs done"]
LEGACY_COLS = [c for c in ROSTER_COLS if c not in ("base", "signals")]  # 10-cell rows from rosters written before 2.3.0


def read_roster(folder):
    """Seats from roster.md. Each seat carries base tier and signals when the row has them, and
    `tier_check`: what scripts/tier.py computes from them, and whether the row's model and effort match."""
    seats = []
    for line in (folder / "roster.md").read_text().splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 9 and cells[0] not in ("label", "seat", "") and not set(cells[0]) <= set("-: "):
            cols = ROSTER_COLS if len(cells) == len(ROSTER_COLS) else LEGACY_COLS
            if len(cells) not in (len(ROSTER_COLS), len(LEGACY_COLS)):
                print(f"warning: roster row '{cells[0]}' has {len(cells)} cells, expected {len(ROSTER_COLS)}",
                      file=sys.stderr)
            row = dict(zip(cols, cells))
            seat = {"label": row["label"], "persona": row["persona"], "agent_type": row["agent type"],
                    "model": row.get("model", ""), "effort": row.get("effort", ""),
                    "agent_id": row.get("agent id", ""), "status": row.get("status", ""),
                    "base": row.get("base") or None,
                    "signals": [x for x in (row.get("signals") or "").replace(",", " ").split() if x != "-"]}
            seat["tier_check"] = tier_check(seat)
            if seat["tier_check"] and seat["tier_check"].get("ok") is False:
                print(f"warning: roster row '{seat['label']}': {seat['tier_check']['note']}", file=sys.stderr)
            seats.append(seat)
    return seats


def tier_check(seat):
    """Recompute a seat's tier with scripts/tier.py. None when the row has no base tier (old rows) or
    the seat is forced (`base` is `forced`: the seats file chose the model, not the signals)."""
    if not seat["base"] or seat["base"] == "forced":
        return None
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tier
    try:
        r = tier.compute(seat["base"], seat["signals"], seat["persona"], seat=seat["label"])
    except ValueError as e:
        return {"ok": False, "note": str(e)}
    ok = (r["model"], r["effort"]) == (seat["model"], seat["effort"])
    return {"ok": ok, "tier": r["tier"], "model": r["model"], "effort": r["effort"],
            "note": "" if ok else f"tier.py gives {r['model']}/{r['effort']} for {seat['base']} "
                                  f"{' '.join(seat['signals']) or '(no signals)'}, row has {seat['model']}/{seat['effort']}"}


def export_seats(folder):
    """roster.md as a forced-mode seats file (see parse_seats)."""
    fields = roster_fields(folder)
    out = []
    if fields.get("playbook"):
        out.append(f"playbook: {fields['playbook']}")
    if fields.get("autonomy"):
        out.append(f"autonomy: {fields['autonomy']}")
    out += ["", "| label | persona | agent type | model | effort | purpose |", "|---|---|---|---|---|---|"]
    for s in read_roster(folder):
        why = f"{s['base']} {' '.join(s['signals'])}".strip() if s["base"] else ""
        out.append(f"| {s['label']} | {s['persona']} | {s['agent_type']} | {s['model']} | {s['effort']} | {why} |")
    return "\n".join(out) + "\n"


def read_arm(root, path):
    """An `--arm` file named by roster.md's `arm:` line: {"file", "disable_playbooks", "disable_personas"}."""
    if not path:
        return None
    f = Path(path) if Path(path).is_absolute() else root / path
    out = {"file": path, "disable_playbooks": [], "disable_personas": []}
    if not f.exists():
        return out | {"error": f"{f} not found"}
    for line in f.read_text().splitlines():
        m = re.match(r"^\s*disable-(playbooks|personas):\s*(.*)$", line)
        if m:
            out[f"disable_{m.group(1)}"] += [x.strip("` ") for x in re.split(r"[,\s]+", m.group(2)) if x.strip("` ")]
    return out


def roster_fields(folder):
    """`key: value` lines above the roster table (status, autonomy, forced, playbook)."""
    out = {}
    for line in (folder / "roster.md").read_text().splitlines():
        m = re.match(r"^([a-z ]+):\s*(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip().strip("`")
    return out


def read_seats_file(path):
    return parse_seats(Path(path).read_text())


def parse_seats(text):
    """A forced-mode seats file: optional `playbook:` / `autonomy:` lines, then a table under
    | label | persona | agent type | model | effort | purpose |"""
    out = {"playbook": None, "autonomy": None, "seats": []}
    header = None
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"^(playbook|autonomy):\s*(\S+)", line)
        if m:
            out[m.group(1)] = m.group(2).strip("`")
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        row = dict(zip(header, cells))
        out["seats"].append({"label": row.get("label", ""), "persona": row.get("persona", ""),
                             "agent_type": row.get("agent type", ""), "model": row.get("model", ""),
                             "effort": row.get("effort", ""), "purpose": row.get("purpose", "")})
    return out


def read_events(folder, now):
    log = folder / "log.md"
    events = []
    if not log.exists():
        return events
    for line in log.read_text().splitlines():
        parts = [p.strip() for p in line.lstrip("- ").split("|")]
        if len(parts) < 4 or parts[2] not in WORKING | STOPPED | {"plan"}:
            continue
        try:
            t = min(parse_time(parts[0]), now)
        except ValueError:
            continue
        events.append({"t": t, "seat": parts[1], "event": parts[2], "job": parts[3],
                       "note": parts[4] if len(parts) > 4 else ""})
    return sorted(events, key=lambda e: e["t"])


def spans(events, now):
    """Per seat: list of (start, end, kind) with kind work or wait."""
    out, open_ = {}, {}

    def close(seat, t):
        start, kind, _ = open_.pop(seat)
        out.setdefault(seat, []).append((start, t, kind))

    for e in events:
        seat = e["seat"]
        if seat in GROUP:
            if e["event"] == "done":
                for s in [s for s, (_, _, job) in open_.items() if job == e["job"]]:
                    close(s, e["t"])
            continue
        if seat in open_:
            close(seat, e["t"])
        if e["event"] in WORKING:
            open_[seat] = (e["t"], "work", e["job"])
        elif e["event"] == "question":
            open_[seat] = (e["t"], "wait", e["job"])
    for seat in list(open_):
        close(seat, now)
    return out


def project_dir(root):
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))


def transcripts(root, since):
    """Session transcripts for this repo touched since `since`: (path, agent id or None)."""
    project = project_dir(root)
    found = []
    if not project.is_dir():
        return found
    floor = since.timestamp() - 60
    for f in project.glob("*.jsonl"):
        if f.stat().st_mtime >= floor:
            found.append((f, None))
        for sub in (project / f.stem / "subagents").glob("agent-*.jsonl"):
            if sub.stat().st_mtime >= floor:
                found.append((sub, sub.stem[len("agent-"):]))
    return found


def family(model):
    for name in PRICES:
        if name in (model or ""):
            return name
    return None


def call_cost(usage, model):
    """Cost of one API call, counting advisor iterations at the advisor's model."""
    parts = usage.get("iterations") or [dict(usage, model=model)]
    total, by_model = 0.0, {}
    for u in parts:
        fam = family(u.get("model") or model)
        if not fam:
            continue
        p = PRICES[fam]
        cc = u.get("cache_creation") or {}
        w1h = cc.get("ephemeral_1h_input_tokens", 0)
        w5m = cc.get("ephemeral_5m_input_tokens", u.get("cache_creation_input_tokens", 0) - w1h)
        c = (u.get("input_tokens", 0) * p[0] + u.get("output_tokens", 0) * p[1]
             + u.get("cache_read_input_tokens", 0) * p[2] + w5m * p[3] + w1h * p[4]) / 1e6
        total += c
        by_model[fam] = by_model.get(fam, 0) + c
    return total, by_model


def costs(root, start, end):
    """Total, per model, per agent id (None = the lead), advisor calls, and tokens per agent id in [start, end]."""
    total, by_model, by_agent, advisor, tokens = 0.0, {}, {}, 0, {}
    for path, agent in transcripts(root, start):
        seen = set()
        for line in path.open():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") != "assistant":
                continue
            m = e.get("message", {})
            if m.get("id") in seen or "usage" not in m:
                continue
            try:
                t = parse_time(e["timestamp"])
            except (KeyError, ValueError):
                continue
            if not start <= t <= end:
                continue
            seen.add(m.get("id"))
            c, bm = call_cost(m["usage"], m.get("model"))
            total += c
            by_agent[agent] = by_agent.get(agent, 0) + c
            t = tokens.setdefault(agent, {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "calls": 0})
            u = m["usage"]
            t["input"] += u.get("input_tokens", 0)
            t["output"] += u.get("output_tokens", 0)
            t["cache_read"] += u.get("cache_read_input_tokens", 0)
            t["cache_write"] += u.get("cache_creation_input_tokens", 0)
            t["calls"] += 1
            for k, v in bm.items():
                by_model[k] = by_model.get(k, 0) + v
            advisor += sum(1 for b in m.get("content", []) if isinstance(b, dict)
                           and b.get("type") == "server_tool_use" and b.get("name") == "advisor")
    return total, by_model, by_agent, advisor, tokens


def entries(path):
    for line in Path(path).open():
        try:
            yield json.loads(line)
        except ValueError:
            continue


def spawn_info(path):
    """What a subagent transcript says spawned: its .meta.json plus the model that actually served it."""
    path = Path(path)
    agent_id = path.stem[len("agent-"):] if path.stem.startswith("agent-") else path.stem
    meta_path = path.with_name(path.stem + ".meta.json")
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    served, first, label = {}, None, None
    for e in entries(path):
        if first is None and e.get("timestamp"):
            first = e["timestamp"]
        if label is None and e.get("type") == "user":
            c = (e.get("message") or {}).get("content")
            text = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c or [] if isinstance(b, dict))
            m = (re.search(r"Your name: `?([\w.-]+)", text) or re.search(r"^You are `([\w.-]+)`", text)
                 or re.search(r"seats/([\w.-]+)\.md", text))
            label = m.group(1).rstrip(".") if m else ""  # "Your name: dev." ends a sentence
        if e.get("type") == "assistant":
            m = (e.get("message") or {}).get("model")
            if m and not m.startswith("<"):
                served[m] = served.get(m, 0) + 1
    return {"agent_id": agent_id, "agent_type": meta.get("agentType"), "model": meta.get("model"),
            "effort": meta.get("effort"), "served_model": max(served, key=served.get) if served else None,
            "description": meta.get("description"), "first": first, "label": label or None}


def spawn_family(sp):
    """Model family a spawn ran on: the served model when known, else the requested alias."""
    return family(sp.get("served_model")) or family(sp.get("model"))


def match_seats(expected, spawns):
    """Check spawns against a seats file. A spawn whose prompt names a row's label ("Your name: <label>",
    "You are `<label>`", or seats/<label>.md) must match that row's agent type and model family. Any other
    spawn fills an unmet seat with the same agent type and family, else counts as a respawn of one.
    Returns (matched [(seat, spawn)], missing seats, off-file spawns: a labelled spawn that doesn't match
    its row, or an unlabelled one whose agent type and family no row has)."""
    rows = {s["label"]: s for s in expected}
    pairs = {(s["agent_type"], family(s["model"])) for s in expected}
    fits = lambda sp, seat: sp.get("agent_type") == seat["agent_type"] and spawn_family(sp) == family(seat["model"])
    matched, met, off, unlabelled = [], set(), [], []
    for sp in spawns:
        seat = rows.get(sp.get("label") or "")
        if seat is not None and not fits(sp, seat):
            off.append(sp)
        elif seat is not None:
            matched.append((seat, sp))
            met.add(seat["label"])
        else:
            unlabelled.append(sp)
    for sp in unlabelled:
        seat = next((s for s in expected if s["label"] not in met and fits(sp, s)), None)
        if seat:
            matched.append((seat, sp))
            met.add(seat["label"])
        elif (sp.get("agent_type"), spawn_family(sp)) not in pairs:
            off.append(sp)
    return matched, [s for s in expected if s["label"] not in met], off


def proactive_read(paths, since=None):
    """'full' when a lead transcript reads proactive/SKILL.md whole (Read with no offset or limit, or a
    plain cat with no sed/head/tail in that command), 'partial' for any other read of it, else 'no'."""
    best = "no"
    for p in paths:
        for e in entries(p):
            if since and e.get("timestamp"):
                try:
                    if parse_time(e["timestamp"]) < since:
                        continue
                except ValueError:
                    pass
            content = (e.get("message") or {}).get("content")
            if e.get("type") != "assistant" or not isinstance(content, list):
                continue
            for b in content:
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                inp = b.get("input") or {}
                if b.get("name") == "Read" and str(inp.get("file_path", "")).endswith("proactive/SKILL.md"):
                    if inp.get("offset") is None and inp.get("limit") is None:
                        return "full"
                    best = "partial"
                elif b.get("name") == "Bash" and "proactive/SKILL.md" in str(inp.get("command", "")):
                    for seg in re.split(r"&&|\|\||;|\n", inp["command"]):
                        if "proactive/SKILL.md" not in seg:
                            continue
                        if re.search(r"\bcat\b", seg) and not re.search(r"\b(sed|head|tail|grep|awk|cut)\b", seg):
                            return "full"
                        best = "partial"
    return best


def turn_start(paths, before):
    """Time of the last user prompt (not a tool result) at or before `before` in the lead transcripts."""
    best = None
    for p in paths:
        for e in entries(p):
            if e.get("type") != "user" or not e.get("timestamp"):
                continue
            c = (e.get("message") or {}).get("content")
            if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                continue
            try:
                t = parse_time(e["timestamp"])
            except ValueError:
                continue
            if t <= before and (best is None or t > best):
                best = t
    return best or before


def logged_questions(folder, job_events):
    """`<lead> -> user` lines in log.md inside the job's window that ask something."""
    log = folder / "log.md"
    if not log.exists() or not job_events:
        return 0
    start, end = job_events[0]["t"], job_events[-1]["t"]
    n = 0
    for line in log.read_text().splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3 or not re.search(r"->\s*user$", parts[1]):
            continue
        try:
            t = parse_time(parts[0])
        except ValueError:
            continue
        text = " ".join(parts[2:]).lower()
        if start <= t <= end and ("?" in text or re.search(r"\bask", text)) and "not ask" not in text:
            n += 1
    return n


def read_expectations(folder, job):
    """Counts from expectations/task-<n>.md (playbooks/patterns.md, Define and Sign-off), or None when the file is missing.

    Rows: | A<k> or E<k> | item | source | build, ask or skip | check |; A rows are the user's asks, where check starts with met or unmet once judged.
    """
    n = job.split()[-1] if job else ""
    path = folder / "expectations" / f"task-{n}.md"
    if not path.exists():
        return None
    out = {"file": str(path.relative_to(folder)), "asks": 0, "build": 0, "ask": 0, "skip": 0, "met": 0, "unmet": 0, "unchecked": 0}
    for line in path.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[0][:1].upper() not in "AE" or not cells[0][1:].strip().isdigit():
            continue
        if cells[0][:1].upper() == "A":
            out["asks"] += 1
        decision = re.match(r"[a-z]*", cells[3].lower()).group()  # "skip: reason" and "build" alike
        if decision not in ("build", "ask", "skip"):
            continue
        out[decision] += 1
        if decision == "build":
            check = cells[4].lower() if len(cells) > 4 else ""
            out["unmet" if check.startswith("unmet") else "met" if check.startswith("met") else "unchecked"] += 1
    return out


def plan_choice(window):
    """The playbook, shape question and size the lead chose, from the job's `plan` line note
    (SKILL.md D1: `<task> · playbook <name> · Q<n> · size <S|M|L>`). Missing parts are None."""
    note = next((e["note"] for e in window if e.get("event") == "plan"), "")
    pb, q, size, routed = (re.search(r, note) for r in (r"playbook\s+([\w-]+)", r"\bQ(\d+|forced)\b",
                                                         r"size\s+([SML]|forced)\b", r"routed\s+([\w-]+)"))
    return {"playbook": pb and pb.group(1), "question": q and q.group(1), "size": size and size.group(1),
            "routed": routed and routed.group(1)}


def write_manifest(folder, job, window, now):
    """manifest.json: the manipulation check for one job (see the module docstring)."""
    root = folder.parent.parent
    fields = roster_fields(folder)
    seats = read_roster(folder)
    lead_paths = [p for p, a in transcripts(root, window[0]["t"] - timedelta(hours=2)) if a is None]
    since = turn_start(lead_paths, window[0]["t"])
    cost, _, by_agent, _, tokens = costs(root, since - timedelta(seconds=5), now)
    subs = sorted(project_dir(root).glob("*/subagents/agent-*.jsonl"))
    spawns = []
    for f in subs:
        sp = spawn_info(f)
        if sp["agent_id"] not in by_agent:  # no model call in this job's window (costs() windows by time)
            continue
        sp["cost_usd"] = round(by_agent.get(sp["agent_id"], 0), 4)
        sp["tokens"] = tokens.get(sp["agent_id"])
        spawns.append(sp)
    by_id = {sp["agent_id"]: sp for sp in spawns}
    # Leads often leave roster ids blank (the id only exists after the spawn returns), so a seat with no id
    # takes the spawn that match_seats pairs with it by label, agent type and model family.
    paired = {seat["label"]: sp for seat, sp in match_seats(seats, [x for x in spawns if x["agent_id"] not in
                                                                      {s["agent_id"] for s in seats}])[0]}
    rows = []
    for s in seats:
        sp = by_id.get(s["agent_id"]) if s["agent_id"] else paired.get(s["label"])
        tc = s["tier_check"]
        rows.append({k: s[k] for k in ("label", "persona", "agent_type", "model", "effort", "agent_id", "base", "signals")}
                    | {"tier": tc.get("tier") if tc else None, "tier_ok": tc.get("ok") if tc else None,
                       "choice_source": "forced" if fields.get("forced") or s["base"] == "forced"
                       else ("signals" if s["base"] else "unrecorded"),
                       "spawned": sp is not None,
                       "actual": {k: sp[k] for k in ("agent_type", "model", "effort", "served_model")} if sp else None,
                       "cost_usd": round(by_agent.get(sp["agent_id"], 0), 4) if sp else 0,
                       "tokens": tokens.get(sp["agent_id"]) if sp else None,
                       # Each distinct agent for this seat, first one first. Two or more means a fresh
                       # respawn, e.g. a pm spawned again for Sign-off (playbooks/patterns.md).
                       "spawns": sorted(({"agent_id": x["agent_id"], "first": x["first"]} for x in spawns
                                         if x is sp or (x["label"] == s["label"] and x["agent_id"] not in
                                                        {r["agent_id"] for r in seats if r["agent_id"]} - {s["agent_id"]})),
                                        key=lambda x: x["first"] or "")})
    roster_ids = {s["agent_id"] for s in seats if s["agent_id"]} | {sp["agent_id"] for sp in paired.values()}
    if not lead_paths and not subs:  # e.g. a sandbox that denies ~/.claude: say so instead of reporting zeros
        record = {"job": job, "written": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "transcripts_readable": False,
                  "forced": bool(fields.get("forced")), "expectations": read_expectations(folder, job)}
        path = folder / "manifest.json"
        data = json.loads(path.read_text()) if path.exists() else {}
        data.setdefault("jobs", {})[job] = record
        data.update({"team": folder.name, "latest": job})
        path.write_text(json.dumps(data, indent=1) + "\n")
        return record
    plan = plan_choice(window)
    record = {
        "job": job, "transcripts_readable": True, "written": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "turn_start": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "forced": bool(fields.get("forced")), "seats_file": fields.get("forced") or None,
        "playbook": fields.get("playbook") or plan.get("playbook") or None, "shape_question": plan.get("question"),
        "size": plan.get("size"), "autonomy": fields.get("autonomy") or None,
        # The shape question's playbook, when an arm or the index turned it off and a simpler one ran.
        "routed_playbook": plan.get("routed") or plan.get("playbook"),
        "arm": read_arm(root, fields.get("arm")),
        "proactive_read": proactive_read(lead_paths, since),
        "questions_to_user": logged_questions(folder, window),
        "questions_source": "log.md lines '<seat> -> user' in the job window that ask",
        "expectations": read_expectations(folder, job),
        "seats": rows,
        "extra_spawns": [sp for sp in spawns if sp["agent_id"] not in roster_ids],
        "cost_usd": round(cost, 4), "lead_cost_usd": round(by_agent.get(None, 0), 4),
        "lead_tokens": tokens.get(None),
    }
    if record["forced"]:
        sf = Path(record["seats_file"])
        sf = sf if sf.is_absolute() else root / sf
        if sf.exists():
            spec = read_seats_file(sf)
            matched, missing, off = match_seats(spec["seats"], spawns)
            record["expected_seats"] = spec["seats"]
            record["missing_seats"] = [s["label"] for s in missing]
            record["off_file_spawns"] = [sp["agent_id"] for sp in off]
            record["forced_ok"] = not missing and not off
        else:
            record["forced_ok"] = None
            record["missing_seats"] = None
            record["seats_file_error"] = f"{sf} not found"
    path = folder / "manifest.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    data.setdefault("jobs", {})[job] = record
    data.update({"team": folder.name, "latest": job})
    path.write_text(json.dumps(data, indent=1) + "\n")
    return record


def fmt_minutes(seconds):
    m = round(seconds / 60)
    if m < 1:
        return f"{round(seconds)}s"
    return f"{m // 60}h{m % 60:02d}m" if m >= 60 else f"{m}m"


def record_spend(task, cost):
    spend = Path(__file__).resolve().parents[2] / "proactive" / "scripts" / "spend.py"
    if not spend.exists():
        return f"spend: not recorded, {spend} not found"
    run = lambda *a: subprocess.run([sys.executable, str(spend), *a], capture_output=True, text=True).stdout.strip()
    if float(run("task", task) or 0) > 0:
        return f"spend: {task} already recorded · today ${float(run('today') or 0):.2f}"
    if not cost:
        return "spend: nothing to record (no cost found)"
    run("add", f"{cost:.2f}", f"team {task}", "--task", task)
    return f"spend: recorded ${cost:.2f} as {task} · today ${float(run('today') or 0):.2f}"


def main():
    args = sys.argv[1:]
    width, show_all = 48, False
    if "--width" in args:
        i = args.index("--width")
        width = int(args[i + 1])
        del args[i:i + 2]
    if "--all" in args:
        show_all = True
        args.remove("--all")
    manifest = "--manifest" in args
    if manifest:
        args.remove("--manifest")
    only_job = None
    if "--job" in args:
        i = args.index("--job")
        only_job = args[i + 1]
        del args[i:i + 2]
    if "--export-seats" in args:
        args.remove("--export-seats")
        if not args:
            sys.exit(__doc__)
        print(export_seats(Path(args[0]).resolve()), end="")
        return
    record = None
    if "--record" in args:
        i = args.index("--record")
        record = args[i + 1]
        del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    folder = Path(args[0]).resolve()
    now = datetime.now(timezone.utc)
    seats = read_roster(folder)
    events = read_events(folder, now)
    slug = folder.name
    if not events:
        print(f"team {slug}: no timed events in log.md yet")
        for s in seats:
            print(f"  {s['label']:<10} {s['model']}/{s['effort']:<7} {s['status']}")
        return

    seat_spans = spans(events, now)
    if show_all:
        window = events
        title = "all jobs"
    else:
        job = only_job or next(e["job"] for e in reversed(events) if e["job"] not in ("", "-"))
        window = [e for e in events if e["job"] == job]
        topic = next((e["note"] for e in window if e["note"]), "")
        title = f"{job} {topic}".strip()
    start = window[0]["t"]
    still_open = any(end == now and end > start for ss in seat_spans.values() for a, end, _ in ss)
    end = now if still_open else window[-1]["t"]
    total = max((end - start).total_seconds(), 60)
    col = total / width

    last_job = {}
    for e in window:
        if e["event"] == "start" or e["seat"] not in last_job:
            last_job[e["seat"]] = f"{e['job']} {e['note']}".strip()

    # The latest job owns every call up to now, including the lead's final report.
    cost_end = now if not show_all else end
    cost, by_model, by_agent, advisor, _ = costs(folder.parent.parent, start - timedelta(seconds=5), cost_end)

    local = lambda t: t.astimezone().strftime("%H:%M")
    state = "running" if still_open else "wall"
    print(f"team {slug} · {title} · {local(start)}–{local(end)} ({fmt_minutes(total)} {state}) · 1 col = {fmt_minutes(col)}")
    if cost:
        lead = by_agent.get(None, 0)
        models = " · ".join(f"{k} ${v:.2f}" for k, v in sorted(by_model.items(), key=lambda kv: -kv[1]))
        print(f"cost ≈ ${cost:.2f} (lead ${lead:.2f} · seats ${cost - lead:.2f} · {models})")
    else:
        print("cost: no session transcripts found for this repo")
    if record:
        print(record_spend(record, cost))
    if manifest and not show_all:
        m = write_manifest(folder, job, window, now)
        if not m["transcripts_readable"]:
            print("manifest: session transcripts aren't readable from here, so seats and proactive are unchecked")
            m = None
    if manifest and not show_all and m:
        spawned = sum(r["spawned"] for r in m["seats"])
        forced = f" · forced ok={m['forced_ok']}" if m["forced"] else ""
        ex = m["expectations"]
        ex = (f" · expectations {ex['build']} build ({ex['met']} met, {ex['unmet']} unmet, {ex['unchecked']} unchecked)"
              f" {ex['ask']} ask {ex['skip']} skip") if ex else " · expectations: none"
        print(f"manifest: playbook {m['playbook'] or '?'} (Q{m['shape_question'] or '?'}, size {m['size'] or '?'}) · "
              f"{spawned} seats spawned · proactive {m['proactive_read']} · "
              f"{m['questions_to_user']} questions to user{forced}{ex}")
    print(f"{WORK} working  {WAIT} waiting on lead  blank idle\n")

    label_w = max([len(s["label"]) for s in seats] + [4])
    job_w = 26
    for s in seats:
        cells = [IDLE] * width
        busy = waiting = 0.0
        for a, b, kind in seat_spans.get(s["label"], []):
            a, b = max(a, start), min(b, end)
            if b <= a and not (a == b == start):
                continue
            secs = (b - a).total_seconds()
            if kind == "work":
                busy += secs
            else:
                waiting += secs
            first = int((a - start).total_seconds() / col)
            last = max(first, int(((b - start).total_seconds() - 1) / col))
            for i in range(max(first, 0), min(last, width - 1) + 1):
                if cells[i] != WORK:
                    cells[i] = WORK if kind == "work" else WAIT
        job = last_job.get(s["label"])
        if job is None and not busy and not waiting:
            print(f"{s['label']:<{label_w}}  {'not used':<{job_w}} |{''.join(cells)}|")
            continue
        job = job or "-"
        job = job if len(job) <= job_w else job[: job_w - 1] + "…"
        idle = max(total - busy - waiting, 0)
        extra = f" · wait {fmt_minutes(waiting)}" if waiting else ""
        seat_cost = by_agent.get(s["agent_id"]) if s["agent_id"] else None
        money = f" · ${seat_cost:.2f}" if seat_cost else ""
        print(f"{s['label']:<{label_w}}  {job:<{job_w}} |{''.join(cells)}| "
              f"busy {fmt_minutes(busy)} · idle {fmt_minutes(idle)}{extra}{money}")

    jobs = list(dict.fromkeys(e["job"] for e in events if e["job"] not in ("", "-")))
    if len(jobs) > UNUSED_AFTER:
        recent = set(jobs[-UNUSED_AFTER:])
        unused = [s["label"] for s in seats
                  if not any(e["seat"] == s["label"] and e["job"] in recent for e in events)]
        if unused:
            print(f"\nunused in the last {UNUSED_AFTER} jobs: {', '.join(unused)}")


if __name__ == "__main__":
    main()
