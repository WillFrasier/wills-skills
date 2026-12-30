#!/usr/bin/env python3
"""Blind manual study: you talk to one assistant per session without knowing if it is solo Claude or /team.

  blind.py plan --pairs m01:m02,m03:m04 [--cap 8]   seal a random plan: which twin gets which arm, and the order
  blind.py plan --add m05:m06                       add more pairs later (drawn the same way)
  blind.py serve [--port 8765]                      the live chat (/) and the grading page (/grade)
  blind.py status                                   progress without revealing arms
  blind.py reveal [--force]                         after grading: unseal, write report.md

The study folder is $BLIND_STUDY (default ~/blind-study), outside the repo. sealed/ holds the arms, raw replies,
time and cost: don't open it until you have run reveal. PREREG.md is the pre-registered analysis.
"""
import json, math, os, random, secrets, string, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from session import Session, load, save, TASKS  # noqa: E402

STUDY = os.path.realpath(os.path.expanduser(os.environ.get("BLIND_STUDY", "~/blind-study")))
KEY = f"{STUDY}/sealed/key.json"
LOCK = threading.Lock()
BUSY = {}  # code -> True while a turn runs
PENDING = {}  # code -> the first message, shown while the session's repo is being set up


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def code():
    return "".join(secrets.choice(string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789") for _ in range(4))


# ---- plan --------------------------------------------------------------------------------------------------------
def draw(pairs, rng, start):
    """Each pair: a coin picks which twin gets the team arm; a balanced list picks which arm goes first."""
    firsts = ["T", "S"] * ((len(pairs) + 1) // 2)
    rng.shuffle(firsts)
    rng.shuffle(pairs)
    out = []
    for i, (a, b) in enumerate(pairs):
        for t in (a, b):
            if not os.path.exists(f"{TASKS}/{t}/spec.json"):
                raise SystemExit(f"no task {t}")
        team_twin = rng.choice([a, b])
        arms = {a: "T" if team_twin == a else "S", b: "T" if team_twin == b else "S"}
        order = sorted((a, b), key=lambda t: arms[t] != firsts[i])
        fam = f"F{start + i + 1}"
        out += [{"code": code(), "task": t, "arm": arms[t], "family": fam} for t in order]
    return out


def plan():
    rng = random.SystemRandom()
    if "--add" in sys.argv:
        key = load(KEY)
        if not key:
            raise SystemExit("no plan yet: run plan --pairs first")
        pairs = [tuple(p.split(":")) for p in arg("--add").split(",")]
        key["sessions"] += draw(pairs, rng, len(key["pairs"]))
        key["pairs"] += [list(p) for p in pairs]
    else:
        if os.path.exists(KEY):
            raise SystemExit(f"a plan exists at {KEY}; use --add, or move the study folder away")
        pairs = [tuple(p.split(":")) for p in arg("--pairs").split(",")]
        key = {"created": time.strftime("%Y-%m-%d %H:%M"), "cap_usd": float(arg("--cap", "8")),
               "pairs": [list(p) for p in pairs], "sessions": draw(pairs, rng, 0),
               "grade_order_seed": rng.randrange(1 << 30)}
    used = set()
    for s in key["sessions"]:
        while s["code"] in used:
            s["code"] = code()
        used.add(s["code"])
    save(KEY, key)
    print(f"sealed: {len(key['sessions'])} sessions in {len(key['pairs'])} pairs at {KEY} (don't open it)")


# ---- status that never names the arm ------------------------------------------------------------------------------
def sessions_public():
    key = load(KEY)
    if not key:
        raise SystemExit("no plan: run `blind.py plan --pairs ...` first")
    out = []
    for i, s in enumerate(key["sessions"], 1):
        chat = load(f"{STUDY}/public/{s['code']}/chat.json") or {}
        g = os.path.exists(f"{STUDY}/grades/{s['code']}.json")
        out.append({"n": i, "code": s["code"], "status": chat.get("status", "not started"), "graded": g,
                    "finished": bool((load(f"{STUDY}/sealed/{s['code']}/state.json") or {}).get("finished"))})
    return key, out


def current():
    key, pub = sessions_public()
    for s, p in zip(key["sessions"], pub):
        if p["status"] in ("not started", "live"):
            return s, p, len(pub)
    return None, None, len(pub)


def status():
    _, pub = sessions_public()
    for p in pub:
        print(f"{p['n']:>2}. {p['code']}  {p['status']:<12} {'graded' if p['graded'] else ''}")


# ---- server ------------------------------------------------------------------------------------------------------
def notes(code_):
    return load(f"{STUDY}/public/{code_}/notes.json") or []


def live_state():
    s, p, total = current()
    if not s:
        return {"done": True, "total": total}
    chat = load(f"{STUDY}/public/{s['code']}/chat.json")
    if not chat:
        brief = open(f"{TASKS}/{s['task']}/prompt.md").read().strip()
        first = PENDING.get(s["code"])
        msgs = [{"who": "you", "turn": 1, "text": first}] if first else []
        if s["code"] in PENDING and first is None:
            msgs = [{"who": "assistant", "turn": 1, "system": True, "text": "(Setup failed. See the relay's terminal.)"}]
        return {"n": p["n"], "total": total, "code": s["code"], "brief": brief, "messages": msgs,
                "busy": BUSY.get(s["code"], False), "started": False, "notes": notes(s["code"])}
    return {"n": p["n"], "total": total, "code": s["code"], "brief": chat["brief"], "messages": chat["messages"],
            "flags": chat["flags"], "busy": BUSY.get(s["code"], False), "started": True,
            "capped": chat.get("cost_capped", False), "notes": notes(s["code"])}


def run_turn(code_, task, arm, cap, text):
    try:
        if os.path.exists(f"{STUDY}/sealed/{code_}/state.json"):
            sess = Session(STUDY, code_)
        else:
            sess = Session.create(STUDY, code_, task, arm, cap)  # a fresh repo: about a minute
        PENDING.pop(code_, None)
        sess.turn(text)
    except Exception as e:
        print(f"turn {code_} failed: {e!r}", file=sys.stderr)
        PENDING[code_] = None
    finally:
        BUSY[code_] = False


def finish_bg(sess):
    try:
        sess.finish(extract=not os.environ.get("BLIND_NO_EXTRACT"))
    except Exception as e:  # keep the server up; status shows the session as not finished
        print(f"finish {sess.code} failed: {e!r}", file=sys.stderr)


def grade_list():
    key, pub = sessions_public()
    done = [s for s, p in zip(key["sessions"], pub) if p["finished"]]
    random.Random(key["grade_order_seed"]).shuffle(done)  # not the order you ran them in
    out = []
    for s in done:
        chat = load(f"{STUDY}/public/{s['code']}/chat.json")
        final = f"{STUDY}/public/{s['code']}/final.patch"
        out.append({"code": s["code"], "brief": chat["brief"], "messages": chat["messages"], "flags": chat["flags"],
                    "where": len(chat["where"]), "notes": notes(s["code"]), "debrief_note": (chat.get("debrief") or {}).get("note", ""),
                    "decisions": chat.get("decisions", []),
                    "final_patch": open(final).read() if os.path.exists(final) else "",
                    "grade": load(f"{STUDY}/grades/{s['code']}.json")})
    return out


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, obj, ctype="application/json", status=200):
        body = obj.encode() if isinstance(obj, str) else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path in ("/", "/live"):
            return self.send(open(f"{HERE}/pages/live.html").read(), "text/html; charset=utf-8")
        if self.path == "/grade":
            return self.send(open(f"{HERE}/pages/grade.html").read(), "text/html; charset=utf-8")
        if self.path == "/api/live":
            return self.send(live_state())
        if self.path == "/api/diff":
            s, _, _ = current()
            p = f"{STUDY}/public/{s['code']}" if s else None
            n = len([f for f in os.listdir(p) if f.endswith(".patch")]) if p and os.path.isdir(p) else 0
            return self.send({"patch": open(f"{p}/turn{n}.patch").read() if n else ""})
        if self.path == "/api/grade":
            return self.send(grade_list())
        self.send({"error": "not found"}, status=404)

    def do_POST(self):
        b = self.body()
        with LOCK:
            s, p, _ = current()
            if self.path == "/api/grade":
                save(f"{STUDY}/grades/{b['code']}.json", {**b, "saved": time.strftime("%Y-%m-%d %H:%M")})
                return self.send({"ok": True})
            if not s:
                return self.send({"error": "study complete"}, status=409)
            if self.path == "/api/note":
                text, tags = (b.get("text") or "").strip(), b.get("tags") or []
                if not text and not tags:
                    return self.send({"error": "empty note"}, status=400)
                os.makedirs(f"{STUDY}/public/{s['code']}", exist_ok=True)
                save(f"{STUDY}/public/{s['code']}/notes.json", notes(s["code"]) + [
                    {"turn": int(b.get("turn", 0)), "tags": tags, "text": text, "busy": BUSY.get(s["code"], False),
                     "at": time.strftime("%H:%M")}])
                return self.send({"ok": True})
            key = load(KEY)
            sess = Session(STUDY, s["code"]) if os.path.exists(f"{STUDY}/sealed/{s['code']}/state.json") else None
            if self.path == "/api/send":
                if BUSY.get(s["code"]):
                    return self.send({"error": "busy"}, status=409)
                text = (b.get("text") or "").strip()
                if not text:
                    return self.send({"error": "empty"}, status=400)
                if not sess:
                    PENDING[s["code"]] = text
                BUSY[s["code"]] = True
                threading.Thread(target=run_turn, args=(s["code"], s["task"], s["arm"], key["cap_usd"], text),
                                 daemon=True).start()
                return self.send({"ok": True})
            if not sess:
                return self.send({"error": "not started"}, status=409)
            if self.path == "/api/where":
                sess.where()
                return self.send({"ok": True})
            if self.path == "/api/flag":
                sess.flag(int(b["turn"]), b["kind"])
                return self.send({"ok": True})
            if self.path == "/api/end":
                if BUSY.get(s["code"]):
                    return self.send({"error": "busy"}, status=409)
                sess.end(b["outcome"], {k: b.get(k) for k in ("guess", "confidence", "effort", "note")})
                threading.Thread(target=finish_bg, args=(sess,), daemon=True).start()
                return self.send({"ok": True})
        self.send({"error": "not found"}, status=404)


def recover():
    """A turn cut off by a server restart: say so in the chat, so the user can send again."""
    key = load(KEY) or {"sessions": []}
    for s in key["sessions"]:
        chat = load(f"{STUDY}/public/{s['code']}/chat.json")
        if chat and chat["status"] == "live" and chat["messages"] and chat["messages"][-1]["who"] == "you":
            sess = Session(STUDY, s["code"])
            sess.chat["messages"].append({"who": "assistant", "turn": chat["messages"][-1]["turn"], "system": True,
                                          "text": "(The relay restarted during this turn. Send your message again.)"})
            sess._save()
        st = load(f"{STUDY}/sealed/{s['code']}/state.json")
        if st and st["status"] in ("accepted", "gave_up") and not st.get("finished"):
            threading.Thread(target=finish_bg, args=(Session(STUDY, s["code"]),), daemon=True).start()


def serve():
    sessions_public()
    recover()
    port = int(arg("--port", "8765"))
    print(f"live chat:  http://127.0.0.1:{port}/\ngrading:    http://127.0.0.1:{port}/grade\nstudy:      {STUDY}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "plan":
        plan()
    elif cmd == "serve":
        serve()
    elif cmd == "status":
        status()
    elif cmd == "reveal":
        from reveal import reveal
        reveal(STUDY, force="--force" in sys.argv)
    else:
        print(__doc__)
