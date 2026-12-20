# Agent notes for this repo

- Skills live in `.agents/skills/<name>/`; conventions are in `CONTRIBUTING.md`.
- **Evals:** before proposing a test plan for a skill change, read `test/apps/*/README.md` and each fixture's `results.md`. Shelf (`test/apps/ts`) covers `team` and `proactive` behavior; PawBox (`test/apps/pawbox`) covers analysis quality; Checkout A/B (`test/apps/checkout-ab`) covers data-science quality. Earlier `results.md` rows are the baseline: compare against them before rerunning `main`.
- Unit tests: `python3 .agents/skills/<name>/tests/test_*.py` and `python3 scripts/test_install.py`.
- A live run loads the globally installed skill. Ask the user before installing a branch globally.
- **`team` skill goal and design rule.** The skill reads the request and picks the playbook and each seat's model by itself. The playbooks (`references/playbooks/`) and personas (`references/personas/`) are what's under test. Task-specific behaviour goes there, never as one-off rules in SKILL.md core or the scripts.
- **Experiments and evals.** Test the skill's own choices: the main arm is plain `/team`, and the manifest logs the playbook, size and models it chose. Forced seats (`--seats`) are only for model comparisons. Never write a skill rule that recites a test task's hidden checks. Confirm a fix on a held-out task, not the one that exposed the failure. State the hypothesis before every run. Paid runs need the user's OK.
