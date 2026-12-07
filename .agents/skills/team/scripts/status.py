#!/usr/bin/env python3
"""Draw a team's seat timeline from roster.md and log.md.

Usage: status.py <team folder> [--width N]

Reads event lines from log.md in the form
  <ISO-8601 UTC time> | <seat> | <event> | <job> | <note>
where event is start, answer (the seat is working), or done, question,
blocked (the seat stopped). Other lines are ignored.
"""
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

WORK, WAIT, IDLE = "█", "░", " "
WORKING = {"start", "answer"}
STOPPED = {"done", "question", "blocked"}


def parse_time(s):
    return datetime.fromisoformat(s.strip().replace("Z", "+00:00"))


def read_roster(folder):
    seats = []
    for line in (folder / "roster.md").read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 9 and cells[0] not in ("label", "") and not set(cells[0]) <= set("-: "):
            seats.append({"label": cells[0], "persona": cells[1], "model": cells[3],
                          "effort": cells[4], "status": cells[8]})
    return seats


def read_events(folder):
    log = folder / "log.md"
    events = []
    if not log.exists():
        return events
    for line in log.read_text().splitlines():
        parts = [p.strip() for p in line.lstrip("- ").split("|")]
        if len(parts) < 4 or parts[2] not in WORKING | STOPPED:
            continue
        try:
            t = parse_time(parts[0])
        except ValueError:
            continue
        events.append({"t": t, "seat": parts[1], "event": parts[2], "job": parts[3],
                       "note": parts[4] if len(parts) > 4 else ""})
    return sorted(events, key=lambda e: e["t"])


def spans(events, now):
    """Per seat: list of (start, end, kind) with kind work or wait."""
    out, open_ = {}, {}
    for e in events:
        seat = e["seat"]
        if seat in open_:
            start, kind = open_.pop(seat)
            out.setdefault(seat, []).append((start, e["t"], kind))
        if e["event"] in WORKING:
            open_[seat] = (e["t"], "work")
        elif e["event"] == "question":
            open_[seat] = (e["t"], "wait")
    for seat, (start, kind) in open_.items():
        out.setdefault(seat, []).append((start, now, kind))
    return out


def fmt_minutes(seconds):
    m = round(seconds / 60)
    return f"{m // 60}h{m % 60:02d}m" if m >= 60 else f"{m}m"


def main():
    args = sys.argv[1:]
    width = 48
    if "--width" in args:
        i = args.index("--width")
        width = int(args[i + 1])
        del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    folder = Path(args[0])
    seats = read_roster(folder)
    events = read_events(folder)
    slug = folder.name
    if not events:
        print(f"team {slug}: no timed events in log.md yet")
        for s in seats:
            print(f"  {s['label']:<10} {s['model']}/{s['effort']:<7} {s['status']}")
        return

    now = datetime.now(timezone.utc)
    seat_spans = spans(events, now)
    start = events[0]["t"]
    still_open = any(end == now for ss in seat_spans.values() for _, end, _ in ss)
    end = now if still_open else events[-1]["t"]
    total = max((end - start).total_seconds(), 60)
    col = total / width

    last_job = {}
    for e in events:
        if e["event"] == "start" or e["seat"] not in last_job:
            last_job[e["seat"]] = f"{e['job']} {e['note']}".strip()

    local = lambda t: t.astimezone().strftime("%H:%M")
    print(f"team {slug} · {local(start)}–{local(end)} ({fmt_minutes(total)}) · 1 col = {fmt_minutes(col) if col >= 60 else f'{col:.0f}s'}")
    print(f"{WORK} working  {WAIT} waiting on lead  blank idle\n")
    label_w = max([len(s["label"]) for s in seats] + [4])
    job_w = 26
    for s in seats:
        cells = [IDLE] * width
        busy = waiting = 0.0
        for a, b, kind in seat_spans.get(s["label"], []):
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
        idle = max(total - busy - waiting, 0)
        job = last_job.get(s["label"], "-")
        job = job if len(job) <= job_w else job[: job_w - 1] + "…"
        extra = f" · wait {fmt_minutes(waiting)}" if waiting else ""
        print(f"{s['label']:<{label_w}}  {job:<{job_w}} |{''.join(cells)}| "
              f"busy {fmt_minutes(busy)} · idle {fmt_minutes(idle)}{extra}")


if __name__ == "__main__":
    main()
