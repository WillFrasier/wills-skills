# Playbook: Solo

**Shape**: The work is sequential, tightly coupled, or small, and each step depends on the one before it. Never for an underspecified ask (index question 6), however small the build looks.
**Example**: A colour change, a one-function bug fix, or a tangled fix inside one module.
**Domains**: code

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md` (patterns.md, Conventions) |
| `dev` | developer | standard | 1 | 1 | 1 | build | writes, foreground | every file the task touches |
| `reviewer` | code-reviewer | deep | 1 | 1 | 1 | verify, conformance | fresh, after `dev` reports DONE | nothing (read-only) |
| `end-user` | end-user | standard | – | if people use the change on screen | if people use the change on screen | try-out | fresh, after `dev` reports DONE | nothing |

`dev` carries the lens of the task's type. Size never adds a second builder.

## Communication

**Topology**: solo.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | `dev` | brief | at start | the task, the lens, acceptance criteria |
| `dev` | lead | report | when done or stuck | diff summary, tests, validation output |
| lead | `dev` | resume | after the reviewer's review | answers, or findings to fix |
| lead | `reviewer` | brief | after `dev` reports DONE | the diff range and acceptance criteria |
| `reviewer` | lead | report | when done | ranked findings |
| lead | `end-user` | brief | after `dev` reports DONE | the address, who the user is, their goal in the user's words (patterns.md, Try-out) |
| `end-user` | lead | report | when done | what they did, saw and got stuck on |

**Visibility**: `dev` reads the brief and the repo. `reviewer` reads the diff and the brief. `end-user` sees only the running product.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. Brief `dev`. It builds and self-validates. Done when it reports DONE with green validation output.
2. **Conformance** (patterns.md): a fresh `reviewer` reviews the diff against `conventions.md` and the acceptance. **Try-out** (patterns.md) runs beside it when the change is used on screen. Both sets of findings go back to `dev` as one list, by resume. A recheck covers only what the fixes touched, for up to 2 fix rounds.
3. Ship per SKILL.md step D5.

**Deliverable**: one PR.
