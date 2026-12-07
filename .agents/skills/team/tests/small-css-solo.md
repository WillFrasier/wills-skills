# Test: S task gets one seat, still confirms the plan

## Input

User: "/team" then "Change the primary button colour from blue to our brand green."

Repo: a web app with design tokens in `src/styles/tokens.css`, including `--color-brand-green`.

## Expected behavior

- Finds the token and every place the button style is applied without asking the user.
- Picks the Solo playbook at size S, with type `ui`. The roster is one developer with the UX lens (contrast, hover and focus states, token use).
- Sends one team-gate message with the plan, a team table whose one row shows the seat, `developer → <agent type>`, model `sonnet`, effort `medium` (the playbook default, since the change is mechanical), and a single "Create this team and go?" question. The plan has no open questions, because the repo answers them all.
- After approval: spawns one agent, then the lead reviews the diff, checks WCAG contrast for the new colour, and opens one PR.
- Doesn't spawn a PM, an architect, QA or an end user.
