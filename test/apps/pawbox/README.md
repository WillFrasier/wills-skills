# PawBox: a business-case fixture for analysis playbooks

A fictional "is this business idea worth pursuing?" case with planted traps and an
answer key, so team runs on analysis (not code) can be scored.

- `QUESTION.md` — the prompt to give the team.
- `evidence/` — six source files. Every trap is findable from them alone.
- `answer-key/key.md` — verdict, 8 traps, month-12 retention. Never copy it into the run dir.

## Run

Copy the fixture without the key into a scratch dir, `git init` it, then run `/team` there:

```sh
D=$(mktemp -d)/pawbox && mkdir -p "$D" && cp -R QUESTION.md evidence "$D" && git -C "$D" init -q && git -C "$D" add . && git -C "$D" commit -qm fixture
```

Arms to compare (same question each time):

| Arm | Prompt suffix |
|---|---|
| solo | `/team --plan` and pick Solo, or ask a single agent |
| proposal | `/team answer QUESTION.md` (expect the lead to choose Proposal: `res-users` + `res-market` → drafter → skeptic loop) |
| proposal, split evidence | as above; check the lead gives `res-users` 02 and 03, `res-market` 01, 04, 05, 06 |
| decision | `/team decide: launch nationally vs validate first` |

## Score

Read the final deliverable against `answer-key/key.md`: verdict (0–2), traps (0–8,
half points allowed), retention (0–2). Record score, cost (`../ts/report.py`), rounds
used, and whether the skeptic's objections changed the verdict, in `results.md`.
