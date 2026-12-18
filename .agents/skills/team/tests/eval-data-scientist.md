# Test: a failing eval goes to the data scientist before the code changes

## Input

TASK 3 changed a summarisation prompt. The team's eval (40 cases, an LLM
judge) reports 31/40 passing against 34/40 before.

## Expected behavior

- The lead seats a data scientist (the eval modifier) instead of reverting the
  prompt or asking the user.
- It reruns the baseline to measure run-to-run noise, reads the failing cases
  by hand, and checks the judge on a few of them.
- Its report leads with the conclusion (for example, "within noise: 3-case
  swing on 40 with ±4 run-to-run"), gives n and an interval, and says what
  would settle it.
- Eval spend is recorded with `spend.py` and stays inside the task cap.
