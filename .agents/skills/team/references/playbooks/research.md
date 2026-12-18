# Playbook: Research

**Shape**: A broad question with parallel sub-questions, such as a technology choice, how a library behaves, or a competitor scan.
**Example**: "Should we move background jobs from cron to a queue?"

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `res-<subq>` | the lens that fits each sub-question (researcher for outside facts, architect, business analyst, data scientist, PM, developer) | standard | 0 (the lead researches) | 3 | 5 | background, in parallel, read-only | nothing |

## Communication

**Topology**: independent.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | each `res-*` | brief | at start | one sub-question, the output format, the sources to prefer, and the boundaries (what is out of scope for it) |
| `res-*` | lead | report | when done | findings with a source or `file:line` for each claim, its confidence, and the open questions |
| lead | one `res-*` | resume | when a gap or conflict needs a follow-up | a targeted follow-up question |

**Visibility**: researchers never see each other's findings. The lead resolves conflicts between them.

## Flow

1. The lead splits the question into non-overlapping sub-questions. Done when every sub-question has a single owner.
2. Researchers work in parallel. Done when every one has reported.
3. The lead synthesizes the findings, marks the conflicts it resolved and those still open, and makes a recommendation. If the recommendation turns on a real trade-off, chain into [`decision.md`](decision.md).

**Deliverable**: a written finding with sources. There is no branch and no PR.
