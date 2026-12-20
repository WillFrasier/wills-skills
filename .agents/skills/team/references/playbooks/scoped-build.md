# Playbook: Scoped build

**Shape**: One buildable feature whose ask is underspecified: it adds or changes something people see or call, gives no acceptance criteria, and leaves product choices open. A short request for a new entity, flow or feature fits; a precise tweak doesn't.
**Example**: "Add saved searches", or "let people export their data".

## Seats

| Seat | Persona | Tier | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `pm` | pm | standard | 1 | 1 | define, sign-off | read-only; fresh for sign-off | `expectations/task-<n>.md` |
| `dev` | developer | standard | 1 | 1 | build | writes | the task's files |
| `critic` | the persona that matches the task's one dominant risk, as in Builder + critic | deep | 0–1 | 0–1 | build | read-only | nothing |
| `reviewer` | code-reviewer | deep | 1 | 1 | verify | after `dev` reports DONE | nothing |
| `end-user` | end-user | standard | – | if UI is involved | verify | after integration | nothing |

The `pm` seat is the point of this playbook: never drop it, and never write its expectations yourself, unless the run's arm file turns the pm off (personas index, Enabled and fallback). This playbook runs at size M or L, never S: an underspecified ask has product choices to make. Size never adds a second builder. If the plan from Define splits into parallel workstreams, chain to Feature squad for the build.

## Communication

**Topology**: hub. The pm and `dev` never talk directly. The lead carries the plan to `dev`, and the sign-off findings back.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `pm` | brief | define, before any build | the brief, the code map, the user model; run Define (patterns.md) |
| `pm` | lead | report | define done | `expectations/task-<n>.md`, the plan, open questions |
| lead | user | (proactive, Asking) | after define, only when there are `ask` rows | the batched questions; the build continues on everything else |
| lead | `dev` | brief | after define | the task, the plan, and every `build` row in `Acceptance:` |
| lead | `critic` | brief / resume | before the build (design), after DONE (diff) | the plan, then the diff range |
| `dev` | lead | report / ping | when done, or for questions | diff summary, evidence, questions |
| lead | `reviewer`, `end-user` | brief | after `dev` reports DONE | the diff and acceptance |
| lead | `pm` (fresh) | brief | after verify findings are fixed | run Sign-off (patterns.md) on the branch the user will review |
| `pm` | lead | report | sign-off done | `signed off: <met>/<n>`, unmet rows |
| lead | `dev` | resume | on findings or unmet rows | accepted findings, unmet rows |

**Visibility**: `pm` reads the brief, the repo and, at sign-off, the result. `dev` reads the brief, the plan and only the findings the lead relays.

## Flow

1. **Define** (patterns.md): before Define, the brief has no acceptance criteria of yours. The pm writes the asks and expectations, and the lead merges the plan, asks the `ask` rows, and re-sizes.
2. **Build**: `dev` builds to every `build` row and self-validates. Any critic reviews the design first and the diff after.
3. **Verify**: `reviewer` (and `end-user` at L). Findings go to `dev`.
4. **Sign-off** (patterns.md): a fresh pm checks every `build` row on the branch the user will review.
5. Ship per SKILL.md step D5. A follow-up from the user about this result adds an `A` row to the same file and runs Build, Verify and Sign-off again.

**Deliverable**: one PR. The description includes the expectations table with its checks.
