# Personas index

The playbook's Seats table decides who is staffed and how many, per size. A persona's "Seat when" line applies only when a type modifier might add that seat. The lead picks shipped personas from this table alone and never reads a persona file: the seat spec gives each seat its file's path, and the seat reads its own lens, what it owns, what it delivers, and any installed skill it reads.

Read-only personas never edit product code. They report findings, and the lead routes each one to the seat that owns the file. Each seat spawns as its persona's **Agent type** below; a seat whose playbook row says it `writes` spawns as `team-builder` whatever its persona. `team-end-user` has browser tools and nothing that reads code.

| Persona | File | Lens in a word | Writes code? | Enabled | Fallback | Agent type |
|---|---|---|---|---|---|---|
| Developer | `developer.md` | builds code | yes, owned files only | yes | – (always on) | `team-builder` |
| QA | `qa.md` | adversarial testing | test files, if assigned | yes | developer | `team-reader` |
| End user | `end-user.md` | uses the product as a user | no | yes | pm | `team-end-user` |
| PM | `pm.md` | scope and product calls | no | yes | user-twin | `team-reader` |
| Business analyst | `business-analyst.md` | pricing, billing, metrics | no | yes | pm | `team-reader` |
| Architect | `architect.md` | what the code really does; seams, contracts, schema | no | yes | developer | `team-reader` |
| UX designer | `ux-designer.md` | layout, flow, interaction | mocks, if assigned | yes | developer | `team-reader` |
| Visual designer | `visual-designer.md` | visual polish | styles, if assigned | yes | developer | `team-reader` |
| Code reviewer | `code-reviewer.md` | diff review | no | yes | developer | `team-reader` |
| Security | `security.md` | auth, secrets, PII, input | no | yes | code-reviewer | `team-reader` |
| Data scientist | `data-scientist.md` | evals, metrics, experiments | analysis scripts, if assigned | yes | researcher | `team-reader` |
| Release engineer | `release-engineer.md` | migrations, deploys, rollback | migrations and CI config, if assigned | yes | architect | `team-reader` |
| Researcher | `researcher.md` | primary sources; the conventions scout | no | yes | developer | `team-reader` |
| Copywriter | `copywriter.md` | user-facing text | copy slots, if assigned | yes | developer | `team-reader` |
| User twin | `user-twin.md` | predicts the user's call | no | yes | developer | `team-reader` |
| Stakeholder twin | `stakeholder-twin.md` | speaks for one stakeholder, from their words | no | yes | user-twin | `team-reader` |

**Enabled and fallback.** A persona that is off, here or in the run's arm file (SKILL.md, `--arm`), is never seated. Its seat's job goes to the **fallback**: that persona's seat when the team has one, otherwise a new seat of it. A fallback that is itself off continues down the column, which always ends at the developer, the one persona that is always on. A fallback never lands on the lead: the lead routes work and never does a seat's job. A fallback seat that judges work (review, conformance, sign-off) is spawned fresh, never the seat that built the work. The gate names each seat that fell back, as `<persona> → <fallback>`. Every persona is on unless an arm file turns it off.

To add a persona to this skill, create `<name>.md` with the same six fields (Seat when, Lens, Owns, Delivers, Conformance, Load) and add a row here. Personas made during a run, and the user's saved ones, live outside the skill (SKILL.md A2, Finding a persona), so updates never touch them.
