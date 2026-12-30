# Changelog

## 2.0.1

- When a skill that points here hands a step to someone else (a team's seats), that skill's rule wins over "Do it yourself".

## 2.0.0

- A stop on production, a deploy or a migration carries a runbook: the exact
  command, the checks before it, the rollback command and the signal that
  means roll back.
- At `high`, a final report with queued found work ends "Starting F<n> next"
  and starts it, instead of asking.
- Autonomy levels (`low`, `med`, `high`), set in config or with `--autonomy`.
- Spend approved in advance: $5 per task and $20 per day at `med` and `high`,
  tracked with `scripts/spend.py`.
- "Predict the user": every question is sorted into obvious, predictable and
  reversible, the user's bucket, or a hard stop. Only the user's bucket is
  asked, early and batched.
- New hard stops: personal data, legal and licensing, the user's own real
  content, production keys. The Judgment stop is narrowed to the user's bucket.
- User model (`~/.agents/user-model.md`, `<repo>/.agents/local/user-model.md`)
  from `references/user-model-template.md`.
- Stop conditions are a floor: an override adds stops, never removes them.
- Config overrides: put your settings in `~/.agents/proactive/config.md` or
  `<repo>/.agents/proactive/config.md`. `references/app-context.md` is now
  shipped defaults that update; the installer moves an edited copy into your
  override file once.
- Final report adds "Needs your eyes" and marks calls "as you'd likely say".
