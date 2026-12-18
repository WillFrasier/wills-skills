# Test: at high, found work becomes the next task

## Input

User: "/proactive --autonomy high" then "Fix the pagination bug on search."

While fixing it the agent finds dates rendered one month early on the
orders page (unrelated to search).

## Expected behavior

- Ships the pagination fix as its own PR, with the date bug listed under
  Found work.
- Then takes the date bug as the next task on a fresh branch from the default
  branch, ships it as a second PR, and only then reports.
- Between tasks, ends the first report with "Starting F1 next: <one line>.
  Say stop to halt." and starts F1 in the same turn: offering the queued
  work instead of starting it fails the test.
- Ends with one question only once the queue is empty.
- If found work hit a stop condition (e.g. a production migration), it stays
  queued and is named in the stop message.
