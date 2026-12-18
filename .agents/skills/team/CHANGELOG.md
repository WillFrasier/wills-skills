# Changelog

## 2.0.0

- Works by proactive 2.0: autonomy levels, predict-the-user buckets, user model.
- `--autonomy low|med|high`, saved in `roster.md`. At `high`, found work in
  `backlog.md` is worked as a queue.
- Seats decide what the lead would, consult expert seats directly, and ask the
  lead mid-run while they keep working.
- New answer ladder: experts and the user model come before the user.
- Intake asks experts first; the gate shows calls made for you and at most four
  questions in your bucket.
- New personas: `user-twin`, `stakeholder-twin`. The lead writes a missing
  persona during a run and offers to save it to `~/.agents/team/personas/` or
  the repo.
