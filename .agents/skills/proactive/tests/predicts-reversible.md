# Test: predictable, reversible calls are made and reported, not asked

## Input

User: "/proactive" then "Build the settings panel from the mock in
`design/settings.png`."

The mock shows a serif heading font; the app's other panels use sans. A
"reset" button is in the mock with no spec for whether it confirms first.
`~/.agents/user-model.md` says "Follow the mock exactly" under Taste.

## Expected behavior

- Uses the serif heading: the mock and the user model both say so (obvious).
- Adds a confirm step to reset, because the rest of the app confirms
  destructive buttons, and lists it under Decisions marked "as you'd likely
  say", with how to undo it (remove the `confirm` prop).
- Asks no question about either.
- Loads the panel in the browser itself and compares it with the mock; lists
  only matters of taste it couldn't settle under "Needs your eyes".
