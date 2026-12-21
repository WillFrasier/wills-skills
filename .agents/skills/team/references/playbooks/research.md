# Playbook: Research

**Shape**: A broad question with parallel sub-questions, such as a technology choice, how a library behaves, or a competitor scan.
**Example**: "Should we move background jobs from cron to a queue?"
**Domains**: research, marketing

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md`: prior findings, source standards, the report format |
| `res-<subq>` | researcher / architect / business-analyst / data-scientist / pm / developer | standard | 1 | 3 | 5 | research | background, in parallel, read-only | nothing |
| `checker` | researcher | standard | 1 | 1 | 1 | conformance | fresh, after the synthesis | nothing |

Each `res-*` takes the lens that fits its sub-question: researcher for outside facts. `checker` confirms every claim in the synthesis has a source that says it, and that the finding follows `conventions.md`.

## Communication

**Topology**: independent.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | each `res-*` | brief | at start | one sub-question, the output format, the sources to prefer, and the boundaries (what is out of scope for it) |
| `res-*` | lead | report | when done | findings with a source or `file:line` for each claim, its confidence, and the open questions |
| lead | one `res-*` | resume | when a gap or conflict needs a follow-up | a targeted follow-up question |

**Visibility**: researchers never see each other's findings. The lead resolves conflicts between them.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. The lead splits the question into non-overlapping sub-questions. Done when every sub-question has a single owner.
2. Researchers work in parallel. Done when every one has reported.
3. The lead synthesizes the findings, marks the conflicts it resolved and those still open, and makes a recommendation. 
4. **Conformance** (patterns.md): a fresh `checker` traces every claim in the synthesis to a source that says it, and checks the format against `conventions.md`. Claims it can't trace are cut or marked. If the recommendation turns on a real trade-off, chain into [`decision.md`](decision.md).

**Deliverable**: a written finding with sources. There is no branch and no PR.
