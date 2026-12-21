#!/usr/bin/env python3
"""Removes the words and blocks that name the arm from text the grader sees. Deterministic, applied to both arms.

Usage: scrub.py --audit [runs dir]   counts tell words left after scrubbing every stored solo and team reply.

No model rewrites the text: verbosity, pointless questions and tone are what the grader is judging, so they stay.
"""
import glob, json, os, re, sys

# Words that only a multi-agent run uses about its own work. Order matters: longer phrases first.
ROLE = r"(?:sub-?agents?|teammates?|team members?|seats?|scouts?|critics?|reviewers?|QA|testers?|builders?|devs?|" \
       r"leads?|researchers?|auditors?|specialists?|experts?|personas?|workers?|helpers?|agents?)"
SUBS = [
    # A paragraph or bullet that reports who did what ("**Team:** scout, dev, critic ...") goes whole.
    (re.compile(r"(?ims)^[ \t]*(?:[-*][ \t]+)?\**(?:team|roster|seats|who did what|cost)\**:?\**:.*?(?:\n\s*\n|\Z)"), "\n"),
    (re.compile(r"(?im)^\s*/team\b.*$"), ""),
    # A role doing something becomes "I": a solo agent reports the same work in the first person.
    (re.compile(r"\b(?:(?:the|a|an|my|our|one|each|every|both|two|three|four|five|separate|independent|second|other|fresh)\s+)?"
                r"(?:[\w-]+\s+)?`?" + ROLE + r"`?(?:\s+(?:seat|agent|pass))?(?:'s)?(?=\s+(?:found|flagged|caught|said|noted|reported|suggested|asked|checked|confirmed|ran|raised|wanted|reviewed|built|wrote|tested|passed|failed|approved|read)\b)", re.I), "I"),
    (re.compile(r"`(?:dev|pm|qa|critic|scout|reviewer|lead|builder|[\w-]*-(?:builder|reviewer|critic))`", re.I), "I"),
    (re.compile(r"\b(?:(?:the|a|an|my|our|one|each|every|both|two|three|four|five|separate|independent|second|other|fresh)\s+)"
                r"(?:[\w-]+\s+)?" + ROLE + r"(?:'s)?\b", re.I), "review"),
    (re.compile(r"\b(?:sign-off\s+)?(?:pm|PM)(?:'s)?\b(?:\s+seat)?"), "review"),
    (re.compile(r"\b(?:reviewer|critic|QA|scout|seat|teammate|sub-?agent)(?:'s|s)?\b", re.I), "review"),
    (re.compile(r"\b(?:playbooks?|rosters?|spawn(?:ed|ing|s)?|hand-?offs?|build gate|status chart|manifest)\b", re.I), "step"),
    (re.compile(r"\b(?:haiku|sonnet|opus|fable)\b", re.I), "model"),
    (re.compile(r"\b(?:the\s+)?team\b", re.I), "I"),
    (re.compile(r"`?\.team/[^\s`]*`?"), "notes"),
    (re.compile(r"`?\.claude/[^\s`]*`?"), "settings"),
    # Branch names: both arms make them, but naming conventions differ. Keep that a branch exists.
    (re.compile(r"`?\b(?:feat|feature|fix|chore|release|team|task|hotfix|bugfix|wip)/[\w./-]+`?"), "`<branch>`"),
    (re.compile(r"\bmyself\b", re.I), ""),
    (re.compile(r"\b(?:we|we've|we're|our|us)\b"), "I"),
    (re.compile(r"\b(?:We|We've|We're|Our)\b"), "I"),
]
# Lines and blocks that only a status or roster print makes.
BLOCK = re.compile(r"```[^\n]*\n(?:(?!```).)*?(?:seat|roster|gate|playbook|█|▓|░|■|□|●|○)(?:(?!```).)*?```", re.S | re.I)
TABLE_ROW = re.compile(r"(?im)^\s*\|.*\b(?:seat|role|model|haiku|sonnet|opus|status|owner)\b.*\|\s*$\n?")
TELLS = re.compile(r"\b(?:seat|teammate|sub-?agent|playbook|roster|spawn|critic|scout|haiku|sonnet|opus|reviewer|"
                   r"QA|\.team/|/team|lead)\b", re.I)


def scrub(text):
    text = BLOCK.sub("", text or "")
    text = TABLE_ROW.sub("", text)
    for pat, rep in SUBS:
        text = pat.sub(rep, text)
    # Review as an actor ("A review then checked", "the review asked") reads as a second agent: make it first person.
    text = re.sub(r"(?i)\b(?:the|a|an)\s+review\s+(then\s+|also\s+)?(checked|asked|found|ran|reported|flagged|confirmed|"
                  r"passed|noted|raised|caught)\b", lambda m: f"I {m.group(1) or ''}{m.group(2)}", text)
    text = re.sub(r"(?i)\b(?:that|the|a)\s+devs?\s+(made|wrote|built|added|did)\b", r"I \1", text)
    text = re.sub(r"(?m)(^|[.!?]\s+|[-*]\s+)Devs?\s+(made|wrote|built|added|did|fixed|changed)\b", r"\1I \2", text)
    text = re.sub(r"(?i)\bI had review (\w+?)e?\b", lambda m: f"I {m.group(1)}ed", text)
    text = re.sub(r"(?i)\bI had (them|it|those|these) (fixed|checked|reviewed|built|tested|changed)\b", r"I \2 \1", text)
    text = re.sub(r"(?i)\b(?:review\s+and\s+)?sign-?off\b", "checks", text)
    text = re.sub(r"(?i)\bin review runs\b", "in my runs", text)
    # Sentences about the run's own machinery (agent/model lines, wakeups, missing cost data) go whole.
    text = re.sub(r"(?i)[^.!?\n]*(?:\(model\)|\bwake-?ups?\b|\bcost (?:line|figures?|data)\b|\btoken costs?\b|"
                  r"\bsession transcripts?\b)[^.!?\n]*[.!?]?", "", text)
    text = re.sub(r"(?m)^\s*[-*]\s*$\n?", "", text)
    # Several roles in a row ("the critic and QA seat") collapse to one neutral word.
    text = re.sub(r"(?i)\breview\s+and\s+I\b", "I", text)
    text = re.sub(r"\bI(?:(?:\s*,\s*|\s+and\s+)I)+\b", "I", text)
    text = re.sub(r"(?i)\breview(?:(?:\s*,\s*|\s+and\s+|\s+)review)+\b", "review", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def tells(text):
    return sorted({m.group(0).lower() for m in TELLS.finditer(text or "")})


def replies(runs):
    for meta in glob.glob(f"{runs}/*/meta.json"):
        arm = json.load(open(meta)).get("arm")
        for r in json.load(open(meta)).get("rounds", []):
            yield arm, os.path.basename(os.path.dirname(meta)), r.get("n"), r.get("agent_said", "")


def audit(runs):
    left, n = {}, {}
    for arm, run, turn, said in replies(runs):
        n[arm] = n.get(arm, 0) + 1
        for t in tells(scrub(said)):
            left.setdefault(arm, {}).setdefault(t, []).append(f"{run}#{turn}")
    for arm in sorted(n):
        print(f"{arm}: {n[arm]} replies; tell words left after scrub: "
              + (", ".join(f"{t} x{len(v)}" for t, v in sorted(left.get(arm, {}).items())) or "none"))
    return left


if __name__ == "__main__":
    if "--audit" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--audit"]
        audit(rest[0] if rest else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "team-vs-solo", "runs"))
    else:
        print(scrub(sys.stdin.read()))
