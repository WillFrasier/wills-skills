#!/usr/bin/env python3
"""Draw a team's seat timeline, wall time and cost from roster.md and log.md.

Usage: status.py <team folder> [--all] [--width N] [--record <task id>]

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


def read_roster(folder):
    seats = []
    for line in (folder / "roster.md").read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 9 and cells[0] not in ("label", "seat", "") and not set(cells[0]) <= set("-: "):
            if len(cells) != 10:
                print(f"warning: roster row '{cells[0]}' has {len(cells)} cells, expected 10", file=sys.stderr)
            seats.append({"label": cells[0], "model": cells[3], "effort": cells[4],
                          "agent_id": cells[6], "status": cells[8]})
    return seats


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


def transcripts(root, since):
    """Session transcripts for this repo touched since `since`: (path, agent id or None)."""
    project = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))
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
    """Total, per model, per agent id (None = the lead), and advisor calls in [start, end]."""
    total, by_model, by_agent, advisor = 0.0, {}, {}, 0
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
            for k, v in bm.items():
                by_model[k] = by_model.get(k, 0) + v
            advisor += sum(1 for b in m.get("content", []) if isinstance(b, dict)
                           and b.get("type") == "server_tool_use" and b.get("name") == "advisor")
    return total, by_model, by_agent, advisor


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
        job = next(e["job"] for e in reversed(events) if e["job"] not in ("", "-"))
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
    cost, by_model, by_agent, advisor = costs(folder.parent.parent, start - timedelta(seconds=5), cost_end)

    local = lambda t: t.astimezone().strftime("%H:%M")
    state = "running" if still_open else "wall"
    print(f"team {slug} · {title} · {local(start)}–{local(end)} ({fmt_minutes(total)} {state}) · 1 col = {fmt_minutes(col)}")
    if cost:
        lead = by_agent.get(None, 0)
        models = " · ".join(f"{k} ${v:.2f}" for k, v in sorted(by_model.items(), key=lambda kv: -kv[1]))
        print(f"cost ≈ ${cost:.2f} (lead ${lead:.2f} · seats ${cost - lead:.2f} · {models}) · advisor calls {advisor}")
    else:
        print("cost: no session transcripts found for this repo")
    if record:
        print(record_spend(record, cost))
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
