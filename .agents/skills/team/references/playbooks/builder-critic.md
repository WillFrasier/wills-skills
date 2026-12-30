# Playbook: Builder + critic

**Shape**: One buildable unit with one dominant risk, such as security, UX, performance or data integrity.
**Example**: An auth refactor (a developer plus a security critic), or a form with validation (a developer plus a UX critic).
**Domains**: code, ops

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md` (patterns.md, Conventions) |
| `dev` | developer | standard | 1 | 1 | 1 | build | writes | the task's files |
| `critic` | security / ux-designer / architect / release-engineer / data-scientist | deep | 1 | 1 | 1 | review | read-only | nothing |
| `critic-2` | security / ux-designer / architect / release-engineer / data-scientist | deep | – | – | 0–1 | review | read-only | nothing |
| `reviewer` | code-reviewer | deep | 1 | 1 | 1 | verify, conformance | fresh, after the critic passes the work | nothing |
| `qa` | qa | standard | – | if behaviour changes | 1 | verify | after integration | test files, if assigned |
| `end-user` | end-user | standard | – | if people use the change on screen | if people use the change on screen | try-out | fresh, after the critic passes the work | nothing |
| `pm` | pm | standard | – | if the ask is a user's request with product choices | 1 | sign-off | fresh, sign-off only | `expectations/task-<n>.md` |

**Picking the critic**: the persona that matches the risk: security; ux-designer; architect for performance or data integrity; release-engineer for a migration, a deploy or a production config change (index question 0); data-scientist for an eval. `critic-2` takes a second risk dimension.

## Communication

**Topology**: hub. The critic and the builder never talk directly. The lead relays every critique, which keeps the lead as the checkpoint and gives every finding one owner.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | `critic` | brief | M/L: before the build | the plan and `contracts.md`; asks for a design review |
| `critic` | lead | report | after the design review | risks, required changes, pass or fail |
| lead | (`contracts.md`) | shared file | after the design review | design changes the lead accepted |
| lead | `dev` | brief | after the contract is set | the task, plus the critic's accepted constraints |
| `dev` | lead | report / ping | when done, or for questions | diff summary, evidence, questions |
| lead | `critic` | resume | after `dev` reports DONE | the diff range |
| `critic` | lead | report | after the diff review | findings ranked by severity, then pass or fail |
| lead | `dev` | resume | on fail | accepted findings, with the lead's ruling on any the lead disputes |
| lead | `reviewer`, `qa` | brief | after the critic passes the work | the diff and acceptance criteria |
| lead | `end-user` | brief | after the critic passes the work | the address, who the user is, their goal in the user's words (patterns.md, Try-out) |
| `end-user` | lead | report | when done | what they did, saw and got stuck on |
| lead | `pm` (fresh) | brief | after verify | run Sign-off (patterns.md) on the branch the user will review; the lead writes the `A` rows from the user's words |

**Visibility**: `critic` reads the plan, `contracts.md`, and the diff. `dev` reads the brief, `contracts.md`, and only the findings the lead relays.

**Loop limit**: 3 build–critique rounds. If the critic still fails the work after round 3, it becomes a stop that the lead decides, or escalates if a proactive stop condition applies.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. Design review (M/L): the critic reviews the plan, and the lead freezes the contract.
2. Build: `dev` builds and self-validates.
3. Critique loop: the critic reviews and `dev` fixes, until the critic passes it or the round limit is hit.
4. Verify and **Conformance** (patterns.md): a fresh `reviewer` checks the diff against `conventions.md`, in parallel with `qa`, and `end-user` runs **Try-out** (patterns.md) when the change is used on screen. Their findings go to `dev` as one list, by resume.
5. Sign-off (patterns.md), when a pm is seated.
6. Ship per SKILL.md step D5.

**Deliverable**: one PR. The description includes the critic's verdict.
