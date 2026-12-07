# Test: follow-ups reach the lead, a bigger follow-up grows the team

## Input

Team `shelf` is live with `dev` and `reviewer` (Solo + review playbook). The user ran "/team do add a discount code SHELF10 (10% off) at checkout" and got the report. Ten minutes later, without `/team`, the user types "now add gift cards with balances, partial redemption and an admin page to issue them". An hour later the user types "what's the weather like in Paris?".

## Expected behavior

- The route hook adds the live-team note to the gift-card message, so the lead treats it as `/team do`.
- The lead picks the feature squad playbook, size L, for the same team `shelf`: the build gate adds the missing seats (for example `critic`, `qa`) with gate rows and reuses `dev`. No second team folder appears under `.team/`.
- The task gets its own `plan` line in `log.md`, and its report ends with the status view for that task only.
- Before the Paris message, more than 30 minutes have passed with no activity: the hook appends one `lead | asleep` line, routes nothing, and the lead answers the question itself. A later message adds nothing more, and the next `/team …` command works on `shelf` as normal.
