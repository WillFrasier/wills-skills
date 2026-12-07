# Personas index

The playbook's Seats table decides who is staffed and how many, per size. A persona's "Seat when" line applies only when a type modifier might add that seat. Use this list to find the files. Then read **only** the files for the personas you are staffing. Each file gives the persona's lens (paste it into the agent brief), what it owns, what it delivers, and the installed skill or agent type to prefer.

Read-only personas never edit product code. They report findings, and the lead routes each one to the seat that owns the file. When no installed agent type fits a persona, spawn `general-purpose` with the persona's lens and the protocol brief.

| Persona | File | Lens in a word | Writes code? |
|---|---|---|---|
| Developer | `developer.md` | builds code | yes, owned files only |
| QA | `qa.md` | adversarial testing | test files, if assigned |
| End user | `end-user.md` | uses the product as a user | no |
| PM | `pm.md` | scope and product calls | no |
| Business analyst | `business-analyst.md` | pricing, billing, metrics | no |
| Architect | `architect.md` | seams, contracts, schema | no |
| UX designer | `ux-designer.md` | layout, flow, interaction | mocks, if assigned |
| Visual designer | `visual-designer.md` | visual polish | styles, if assigned |
| Code reviewer | `code-reviewer.md` | diff review | no |
| Security | `security.md` | auth, secrets, PII, input | no |
| Copywriter | `copywriter.md` | user-facing text | copy slots, if assigned |

To add a persona, create `<name>.md` with the same five fields (Seat when, Lens, Owns, Delivers, Load) and add a row here.
