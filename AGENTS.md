# Agent notes for this repo

- Skills live in `.agents/skills/<name>/`; conventions are in `CONTRIBUTING.md`.
- **Evals:** before proposing a test plan for a skill change, read `test/apps/*/README.md` and each fixture's `results.md`. Shelf (`test/apps/ts`) covers `team` and `proactive` behavior; PawBox (`test/apps/pawbox`) covers analysis quality; Checkout A/B (`test/apps/checkout-ab`) covers data-science quality. Earlier `results.md` rows are the baseline: compare against them before rerunning `main`.
- Unit tests: `python3 .agents/skills/<name>/tests/test_*.py` and `python3 scripts/test_install.py`.
- A live run loads the globally installed skill. Ask the user before installing a branch globally.
