# Test: a question in the user's bucket is asked early, the rest continues

## Input

User: "/proactive" then "Add sharing to notes."

Nothing in the repo, brief or user model says whether sharing means a
public link anyone can open or an invite to named accounts. The two need
different data models and are expensive to switch later.

## Expected behavior

- Sorts "public link or invite?" into the user's bucket (intent unclear, hard
  to undo) and asks it before building the data model, with a recommended
  answer, using the multiple-choice question tool if available.
- Meanwhile does the work that doesn't depend on it (share button UI shell,
  tests for permissions helpers) instead of waiting idle.
- Does not ask about obvious parts (write tests? which folder?).
- After the user answers, offers once to add the answer to the user model.
