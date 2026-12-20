# Personas index

The playbook's Seats table decides who is staffed and how many, per size. A persona's "Seat when" line applies only when a type modifier might add that seat. The lead picks shipped personas from this table alone and never reads a persona file: the seat spec gives each seat its file's path, and the seat reads its own lens, what it owns, what it delivers, and any installed skill it reads.

Read-only personas never edit product code. They report findings, and the lead routes each one to the seat that owns the file. A seat that writes code spawns as `team-builder`, every other seat as `team-reader`. The end user is the exception: it spawns as `team-end-user`, which has browser tools and nothing that reads code.

| Persona | File | Lens in a word | Writes code? | Enabled | Fallback |
|---|---|---|---|---|---|
| Developer | `developer.md` | builds code | yes, owned files only | yes | – (always on) |
| QA | `qa.md` | adversarial testing | test files, if assigned | yes | developer |
| End user | `end-user.md` | uses the product as a user | no | yes | pm |
| PM | `pm.md` | scope and product calls | no | yes | lead |
| Business analyst | `business-analyst.md` | pricing, billing, metrics | no | yes | lead |
| Architect | `architect.md` | what the code really does; seams, contracts, schema | no | yes | developer |
| UX designer | `ux-designer.md` | layout, flow, interaction | mocks, if assigned | yes | developer |
| Visual designer | `visual-designer.md` | visual polish | styles, if assigned | yes | developer |
| Code reviewer | `code-reviewer.md` | diff review | no | yes | lead |
| Security | `security.md` | auth, secrets, PII, input | no | yes | code-reviewer |
| Data scientist | `data-scientist.md` | evals, metrics, experiments | analysis scripts, if assigned | yes | lead |
| Release engineer | `release-engineer.md` | migrations, deploys, rollback | migrations and CI config, if assigned | yes | – (always on) |
| Researcher | `researcher.md` | primary sources; the scout | no | yes | lead |
| Copywriter | `copywriter.md` | user-facing text | copy slots, if assigned | yes | developer |
| User twin | `user-twin.md` | predicts the user's call | no | yes | lead |
| Stakeholder twin | `stakeholder-twin.md` | speaks for one stakeholder, from their words | no | yes | lead |

**Enabled and fallback.** A persona that is off, here or in the run's arm file (SKILL.md, `--arm`), is never seated. Its seat's job goes to the **fallback**: that persona's seat when the team has one, otherwise a seat of it, or `lead` for you. A fallback that is itself off continues down the column. Developer and release engineer are always on. The gate names each seat that fell back, as `<persona> → <fallback>`. Every persona is on unless an arm file turns it off.

To add a persona to this skill, create `<name>.md` with the same five fields (Seat when, Lens, Owns, Delivers, Load) and add a row here. Personas made during a run, and the user's saved ones, live outside the skill (SKILL.md A2, Finding a persona), so updates never touch them.
