# Personas index

The playbook's Seats table decides who is staffed and how many, per size. A persona's "Seat when" line applies only when a type modifier might add that seat. The lead picks shipped personas from this table alone and never reads a persona file: the seat spec gives each seat its file's path, and the seat reads its own lens, what it owns, what it delivers, and any installed skill it reads.

Read-only personas never edit product code. They report findings, and the lead routes each one to the seat that owns the file. A seat that writes code spawns as `team-builder`, every other seat as `team-reader`. The end user is the exception: it spawns as `team-end-user`, which has browser tools and nothing that reads code.

| Persona | File | Lens in a word | Writes code? |
|---|---|---|---|
| Developer | `developer.md` | builds code | yes, owned files only |
| QA | `qa.md` | adversarial testing | test files, if assigned |
| End user | `end-user.md` | uses the product as a user | no |
| PM | `pm.md` | scope and product calls | no |
| Business analyst | `business-analyst.md` | pricing, billing, metrics | no |
| Architect | `architect.md` | what the code really does; seams, contracts, schema | no |
| UX designer | `ux-designer.md` | layout, flow, interaction | mocks, if assigned |
| Visual designer | `visual-designer.md` | visual polish | styles, if assigned |
| Code reviewer | `code-reviewer.md` | diff review | no |
| Security | `security.md` | auth, secrets, PII, input | no |
| Data scientist | `data-scientist.md` | evals, metrics, experiments | analysis scripts, if assigned |
| Release engineer | `release-engineer.md` | migrations, deploys, rollback | migrations and CI config, if assigned |
| Researcher | `researcher.md` | primary sources; the scout | no |
| Copywriter | `copywriter.md` | user-facing text | copy slots, if assigned |
| User twin | `user-twin.md` | predicts the user's call | no |
| Stakeholder twin | `stakeholder-twin.md` | speaks for one stakeholder, from their words | no |

To add a persona to this skill, create `<name>.md` with the same five fields (Seat when, Lens, Owns, Delivers, Load) and add a row here. Personas made during a run, and the user's saved ones, live outside the skill (SKILL.md A2, Finding a persona), so updates never touch them.
