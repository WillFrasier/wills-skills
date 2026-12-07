# Playbook: Audit

**Shape**: A review of existing code, or of a diff, through several lenses.
**Example**: "Audit the payments module before launch."

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `audit-<lens>` | one per lens: security, code-reviewer, qa (test gaps), ux-designer, architect (performance or structure) | deep | 2 | 3 | 4–5 | background, in parallel, read-only | nothing |

Choose lenses by the risk the code carries, not by habit.

## Communication

**Topology**: independent.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | each `audit-*` | brief | at start | the scope (paths or a diff range), its lens only, and the severity scale |
| `audit-*` | lead | report | when done | findings, each with `file:line`, severity, evidence, and a suggested fix |
| lead | one `audit-*` | resume | to verify a disputed finding | a request to reproduce the finding or withdraw it |

**Visibility**: auditors never see each other's findings.

## Flow

1. Auditors review in parallel.
2. The lead dedupes the findings, ranks them by severity, and verifies the top findings itself, either by reading the code or by asking the auditor to reproduce. Done when every high-severity finding is either confirmed or dropped with a reason.
3. If the user asked for fixes, chain into [`sweep.md`](sweep.md) for repeated fixes or [`builder-critic.md`](builder-critic.md) for targeted ones.

**Deliverable**: a ranked findings report, or a PR if fixes were requested.
