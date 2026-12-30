# Playbook: Audit

**Shape**: A review of existing code, or of a diff, through several lenses.
**Example**: "Audit the payments module before launch."
**Domains**: code

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md`: what the code is meant to follow, so auditors judge against the repo's rules, not taste |
| `audit-<lens>` | security / code-reviewer / qa / ux-designer / architect | deep | 2 | 3 | 4–5 | review | background, in parallel, read-only | nothing |
| `verifier` | code-reviewer | deep | 1 | 1 | 1 | conformance | fresh, after the audits | nothing |

One `audit-*` per lens: security, code-reviewer, qa (test gaps), ux-designer, architect (performance or structure). Choose lenses by the risk the code carries, not by habit. `verifier` reproduces every high-severity finding or drops it with a reason.

## Communication

**Topology**: independent.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | each `audit-*` | brief | at start | the scope (paths or a diff range), its lens only, and the severity scale |
| `audit-*` | lead | report | when done | findings, each with `file:line`, severity, evidence, and a suggested fix |
| lead | one `audit-*` | resume | to verify a disputed finding | a request to reproduce the finding or withdraw it |

**Visibility**: auditors never see each other's findings.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. Auditors review in parallel, against `conventions.md` and their lens.
2. The lead dedupes the findings and ranks them by severity. **Conformance** (patterns.md): the fresh `verifier` reproduces every high-severity finding. Done when every high-severity finding is either confirmed or dropped with a reason.
3. If the user asked for fixes, chain into [`sweep.md`](sweep.md) for repeated fixes or [`builder-critic.md`](builder-critic.md) for targeted ones.

**Deliverable**: a ranked findings report, or a PR if fixes were requested.
