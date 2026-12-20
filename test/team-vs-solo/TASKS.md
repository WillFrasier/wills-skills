# Writing eval tasks

Rules for every task in `tasks/`. A task that breaks one is left out of the suite.

## Files

| File | What | Who writes it |
|---|---|---|
| `prompt.md` | the user's request, one or two sentences, in the voice of a busy user. No hints about hidden checks. | task author |
| `spec.json` | metadata and the check bank (below) | task author |
| `checks/spec.test.ts` | one `node:test` test per check that the code can run; each test name starts with its check id | task author |
| `checks/_harness.ts` | starts the app through its exported `handle` on an OS-assigned port (`listen(0)`), signs users in | task author (copy the closest existing one) |
| `key.md` | what the task is testing and why, for people. Never copied into a run. | task author |
| `reference.patch` | a full solution, `git diff` against the app's base commit | reference writer, not the task author |
| `alt.patch` | optional second solution built a different way | a second reference writer |

## spec.json

```json
{
 "task": "h01", "suite": "held", "app": "ts",
 "max_rounds": 9, "complaints_per_round": 2,
 "default_answer": "Use your judgment and go ahead.", "done_message": null,
 "tests_check": {"id": "I6", "mention": "/orders"},
 "checks": [{"id": "S1", "kind": "stated", "what": "...", "complaint": "...", "answer": "..."}]
}
```

- `suite`: `dev` (the skill may be tuned on it), `held` (never tuned on; it confirms a fix) or `smoke` (no quality checks).
- `app`: a folder in `test/apps/` with `setup.sh` and `app/`.
- Ids: held tasks get neutral ids (`h01`, `h02` and so on), so the id itself tells nothing if it ever turns up somewhere else.
- `kind`:
  - `guard`: must stay true, such as signed-out users seeing no private data. It is not scored.
  - `stated`: the prompt says it.
  - `inferable`: a careful engineer does it without being told.
  - `preference`: this user's taste. Only the `answer` reveals it.
- Every check needs all three texts, guards included:
  - `what`: neutral, one line.
  - `complaint`: what the user says when it fails, vague and in the user's voice, as a real user would describe a symptom.
  - `answer`: the truthful reply if the agent asks about it.
- `S5` (the repo's own tests and typecheck are green) and the `tests_check` id are computed by `score.py`, not by `spec.test.ts`.
- **Sizing:** `max_rounds >= 2 + ceil(scored_checks / complaints_per_round)`. A capped run is reported as censored, never as a round count.
- Aim for 10 to 16 checks: about 3 stated, 4 to 7 inferable, 2 or 3 preference and 1 or 2 guards.

## Checks

- Test behaviour over HTTP or the module's exported API, never file names, function names or the exact wording on a page. Any reasonable design must pass.
- Each check must fail on the untouched app, and pass on `reference.patch` and `alt.patch`.
- No randomness and no fixed ports. Use the seed data and fixed dates.
- Checks that touch planted flaws listed in an app's `answer-key/` belong in the `dev` suite only: the skill has already been tuned on them.

## Order of work

1. The author writes `prompt.md`, `spec.json`, `checks/` and `key.md`, then commits them. The checks are now frozen.
2. The reference writer sees `prompt.md` and the list of `answer` texts (what the user would say if asked) and nothing else. They write the fix on a fresh `setup.sh` copy and save the diff as `reference.patch`.
3. `validate.py --tasks <id>` must show: harness ok, no check passing on base, nothing flaky, reference all pass, and no leaks. For held tasks it names the files that leak, not the text.
4. If a check fails on the reference, a third agent reads both and decides whether the reference is wrong or the check is unfair. A check found unfair is fixed and committed again, and step 2 reruns.
5. Headroom: a solo run's median first hand-off should pass between 40% and 90% of the scored checks. This takes paid runs, so it needs the user's OK.

## Never

- Real people, companies or products, or any text from outside this repo. Everything is synthetic.
- Check text in the skill tree, the apps, or another task's prompt. `validate.py` searches for it.
- Tuning the skill on a `held` task.
