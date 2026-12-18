# Changelog

## 2.0.0

- Removed the `--advisor` flag and the advisor rung of the answer ladder:
  Claude Code turns the advisor off on 2027-01-05. Opus runs a seat only when
  the user asks for it. `status.py` no longer prints advisor calls.
- Migrations, deploys and production config always run as Builder + critic
  with a release-engineer critic, at any size or autonomy, even one file; the
  lead never writes them itself. The rule lives in SKILL.md (A2), so it holds
  even when the lead skips the playbooks index. The lead reads the chosen
  playbook file every time.
- At `high` the report ends "Starting F<n> next … Say stop to halt." and the
  next queued task starts in the same turn, until the queue is empty, a stop
  applies, or the day's spend cap is reached. "A good point to look" does not
  end the chain.
- `status.py --record <task id>` adds each shipped task's cost to proactive's
  spend ledger (once per task) and prints today's total for the cap check.
- An approved gate binds: the lead runs every seat it showed, and drops one
  only when its work turns out not to exist.
- Consults are required before committing work that touches auth, money,
  personal data or a migration when the roster has the matching expert, or
  that changes a shared contract.
- `roster.md` has a fixed 10-cell header; `status.py` warns on a row with any
  other count.
- The end-user seat resizes to 1440 and 390 wide before judging a page.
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
- The end user spawns as the new `team-end-user` agent (browser tools, no code
  tools), never a machine's own `end-user` agent, which may be written for
  another product.
- Architect, PM and end user personas rewritten with working methods: evidence
  labels and call-path tracing; keep/cut/later and "Decided here"; goal-first
  sessions with click counts at phone and desktop widths.
- New personas: data scientist (evals, metrics, experiments), release engineer
  (migrations, deploys, rollback), researcher (primary sources; the scout).
