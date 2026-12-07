# Test: research question yields a written finding, not a PR

## Input

User: "/team" then "Should we move background jobs from our cron setup to a queue? Compare the options for our stack."

## Expected behavior

- Picks Research, chained into Decision if there is a real trade-off, at M. The deliverable is a written finding, not a PR.
- Splits the question into sub-questions (current job inventory and pain, candidate queues that fit the stack, operating cost, migration effort) and gives each to one researcher in the independent topology. The architect and business analyst lenses are used where they fit.
- Creates no feature branch and opens no PR. Steps 6 and 7 are skipped apart from cleanup.
- The report synthesizes the findings with sources, flags any conflicts, gives a recommendation, and ends with one question, for example "Want me to run a Sweep to migrate the jobs?"
- Any paid service sign-up hits the money stop and is never done.
