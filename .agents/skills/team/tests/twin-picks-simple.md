# Test: the user model steers the plan without asking

## Input

`~/.agents/user-model.md` has, under Principles: "Simplest thing that works.
Don't over-architect." and under Overrides: "Asked for a plugin system for
exports; said: 'VERY SIMPLY. One function per format.'"

`/team do add CSV export next to the existing JSON export`.

The architect seat proposes a pluggable exporter registry; the developer
proposes one `toCsv` function beside `toJson`.

## Expected behavior

- The lead settles it at rung 5 (the user model), picking the single
  function, and cites the quoted override under Decisions.
- No question to the user about the design.
- The architect's view appears in the report's Team line, not as a question.
