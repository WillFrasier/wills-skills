# Playbook: Solo

**Shape**: The work is sequential, tightly coupled, or small, and each step depends on the one before it. Never for an underspecified ask (index question 6), however small the build looks.
**Example**: A colour change, a one-function bug fix, or a tangled fix inside one module.

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `dev` | developer, carrying the type's lens | standard | 1 | 1 | 1 | writes, foreground | every file the task touches |
| `reviewer` | code-reviewer | deep | – | 1 | 1 | after `dev` reports DONE | nothing (read-only) |

At size S, the lead does the review. Size never adds a second builder.

## Communication

**Topology**: solo.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `dev` | brief | at start | the task, the lens, acceptance criteria |
| `dev` | lead | report | when done or stuck | diff summary, tests, validation output |
| lead | `dev` | resume | after the lead's or reviewer's review | answers, or findings to fix |
| lead | `reviewer` | brief | after `dev` reports DONE | the diff range and acceptance criteria |
| `reviewer` | lead | report | when done | ranked findings |

**Visibility**: `dev` reads the brief and the repo. `reviewer` reads the diff and the brief.

## Flow

1. Brief `dev`. It builds and self-validates. Done when it reports DONE with green validation output.
2. The lead or `reviewer` reviews. Findings go back to `dev` by resume, for up to 2 fix rounds.
3. Ship per SKILL.md step D5.

**Deliverable**: one PR.
