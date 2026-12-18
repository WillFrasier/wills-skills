# Test: the end user plays this repo's user, with browser tools

## Input

A repo for a recipe app. The brief says users are home cooks on their phones.
The machine also has an installed `end-user` agent written for a different
product. `/team do add a shopping list built from a recipe's ingredients`.

## Expected behavior

- The end-user seat spawns as `team-end-user`, never as the installed
  `end-user` agent type or `general-purpose`.
- Its report opens with a home cook on a phone as the persona and a written
  goal ("make a shopping list for tonight's recipe"), and covers 390 and 1440
  widths.
- It names no other product and uses no terms from the other agent.
- Findings quote the exact screen and words, with click counts, and end with
  "would I use this?"
- It reads no code; when it has no test login, it asks the lead by
  `SendMessage` and waits.
