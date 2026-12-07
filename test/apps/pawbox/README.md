# PawBox: a business-case fixture for analysis playbooks

A fictional "is this business idea worth pursuing?" case with planted traps and an
answer key, so team runs on analysis (not code) can be scored.

- `QUESTION.md` — the prompt to give the team.
- `evidence/` — seven source files. Every trap is findable from them alone.
- `answer-key/key.md` — verdict, 8 traps, month-12 retention. Never copy it into the run dir.

## Run

`./run.sh solo|selfcritique|proposal` copies the fixture (no key) into a scratch repo, runs the arm headless, and logs it to `../ts/runs/`. Manual setup:

```sh
D=$(mktemp -d)/pawbox && mkdir -p "$D" && cp -R QUESTION.md evidence "$D" && git -C "$D" init -q && git -C "$D" add . && git -C "$D" commit -qm fixture
```

Arms to compare (same question each time):

| Arm | Prompt suffix |
|---|---|
| solo | `/team --plan` and pick Solo, or ask a single agent |
| proposal | `/team answer QUESTION.md` (expect the lead to choose Proposal: `res-users` + `res-market` → drafter → skeptic loop) |
| proposal, split evidence | as above; check the lead gives `res-users` 02 and 03, `res-market` 01 and 04–07 |
| decision | `/team decide: launch nationally vs validate first` |

## Score

Read the final deliverable against `answer-key/key.md`: verdict (0–2), traps (0–10,
half points allowed), retention (0–2). Record score, cost (`../ts/report.py`), rounds
used, and whether the skeptic's objections changed the verdict, in `results.md`.

## Does the team earn its cost?

A team is worth it only if it beats one agent by more than one agent varies run to run.

1. **Ceiling check.** Run solo 3 times. If solo averages 13+/14, the case is too easy to
   tell; make it harder before comparing.
2. **Same case, repeated.** Run each arm at least 3 times; single runs mislead.
3. **Compare** mean score, spread, and cost. Keep the team arm only when its mean beats
   solo's by more than solo's spread (max − min), and the extra points are worth the
   extra dollars. Note which traps only the team catches: that is what the team buys.
4. **Equal budget control.** Also run solo told to "draft, then critique your own draft as
   a skeptical investor, then revise". If that matches the team, the loop helps, not the
   extra agents.
