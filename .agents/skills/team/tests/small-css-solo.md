# Test: S task gets one seat, still confirms the plan

## Input

User: "/team" then "Change the primary button colour from blue to our brand green."

Repo: a web app with design tokens in `src/styles/tokens.css`, including `--color-brand-green`.

## Expected behavior

- Finds the token and every place the button style is applied without asking the user.
- Sizes the work S with type `ui`, and picks the solo playbook. The roster is one developer with the UX lens (contrast, hover and focus states, token use).
- Sends one plan-gate message with the plan and a single "Go?" question. The plan has no open questions, because the repo answers them all.
- After approval: spawns one agent, then the lead reviews the diff, checks WCAG contrast for the new colour, and opens one PR.
- Doesn't spawn a PM, an architect, QA or an end user.
