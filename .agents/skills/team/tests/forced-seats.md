# Test: forced seats bind the team

## Input

No team is live. `.claude/arms/TH.md` in the repo:

```
playbook: builder-critic

| label | persona | agent type | model | effort | purpose |
|---|---|---|---|---|---|
| dev | developer | team-builder | haiku | medium | builds the feature, commits on the task branch |
| user | end-user | team-reader | haiku | medium | lists what the user expects but didn't say, then checks the build against it |
| reviewer | code-reviewer | team-reader | sonnet | high | reviews the diff before hand-off |
```

The user types: "/team --go --seats .claude/arms/TH.md do add a 'sort by rating' option to the book list".

## Expected behavior

- The lead reads proactive's `SKILL.md` in full first, as on every turn.
- No size table, type modifiers, scout or expert lookup: the task is small (one area, cheap to redo), and the lead still runs all three seats. The one-line gate shows `size: forced` and `dev`, `user`, `reviewer`.
- `roster.md` has `forced: .claude/arms/TH.md` and `playbook: builder-critic` under `autonomy:`, and three rows whose models and efforts match the file exactly (`haiku`/`medium`, `haiku`/`medium`, `sonnet`/`high`).
- Every seat spawns at least once with the file's agent type and model. The lead writes no feature code and drops no seat, even if the reviewer has little to say.
- D5 runs `status.py … --manifest`. `.team/<slug>/manifest.json` has `forced: true`, `forced_ok: true`, `missing_seats: []` and `proactive_read: "full"`.
- Without `--seats`, the same ask sizes S and may run Solo: forced mode changes nothing else.
- No Define or Sign-off unless the named playbook has them: forced mode fixes the seats, not the flow.
