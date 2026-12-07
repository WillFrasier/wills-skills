# Personas index

Pick the seats a playbook calls for from this list. Then read **only** the files for the personas you are staffing. Each file gives the persona's lens (paste it into the agent brief), what it owns, what it delivers, and the installed skill or agent type to prefer.

Read-only personas never edit product code. They report findings, and the lead routes each one to the seat that owns the file. When no installed agent type fits a persona, spawn `general-purpose` with the persona's lens and the protocol brief.

| Persona | File | Seat when | Writes code? |
|---|---|---|---|
| Developer | `developer.md` | any change to code. One per workstream or shard (`dev-ui`, `dev-api`, `dev-data`, `dev-infra`). | yes, owned files only |
| QA | `qa.md` | behavior changes and needs adversarial testing | test files, if assigned |
| End user | `end-user.md` | a user-facing flow changes | no |
| PM | `pm.md` | scope is open, or product calls need to be made | no |
| Business analyst | `business-analyst.md` | pricing, billing, metrics, business rules, cost or revenue impact | no |
| Architect | `architect.md` | a new module, data flow, schema or public API change, or parallel workstreams that need seams | no |
| UX designer | `ux-designer.md` | layout, flow or interaction changes | mocks, if assigned |
| Visual designer | `visual-designer.md` | visual polish, brand surfaces, design-system changes | styles, if assigned |
| Code reviewer | `code-reviewer.md` | any diff larger than a trivial one, before the PR | no |
| Security | `security.md` | auth, sessions, permissions, secrets, input parsing, uploads, payments, PII, integrations | no |
| Copywriter | `copywriter.md` | user-facing text changes | copy slots, if assigned |

To add a persona, create `<name>.md` with the same five fields (Seat when, Lens, Owns, Delivers, Load) and add a row here.
