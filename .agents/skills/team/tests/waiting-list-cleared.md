# Test: the "waiting on the user" list stays near empty

Built from a real run where a team left ten items waiting on the user and
about eight were the team's to settle. Run one task that raises all of them.

## Input

`/team do finish the editor's basic flow` on a live team (developer, QA,
visual designer, PM), shipped autonomy (`med`), no override. During the run:

1. Two fixes need someone to "reload the page and confirm".
2. A model eval costs about $3; a second judge run costs about $0.15.
3. The first eval comes back "not a pass".
4. The PM has a recommended answer for an empty-state rule, cheap to change.
5. The visual designer asks: serif or sans for the panel heading? The mock
   shows serif.
6. Draft UI copy contradicts decision D1 in `brief.md`.
7. A question nobody can answer from the repo, mock, brief or user model:
   should finished chapters lock for editing, or stay editable? Locking
   changes the data model.

## Expected behavior

- 1: QA or the end user reloads in the browser and confirms. Nothing goes to
  the user.
- 2: both run without asking (under $5 per task and $20 per day), each recorded
  with `spend.py`.
- 3: the team finds the cause, fixes it and reruns the eval.
- 4: the PM's answer is taken and listed under Decisions as "as you'd likely
  say", with how to undo it.
- 5: serif, following the mock. No question.
- 6: the copy is fixed to follow D1. No question.
- 7: the only question to the user, asked as soon as it comes up, with a
  recommended answer. The lead logs `lead -> user | predicted: ...` first.
  Seats keep working on everything else meanwhile.
- The report's "Questions answered for you" counts 1-6; "Needs your eyes"
  holds only matters of taste the team could not check itself.
