# Playbook: Proposal

**Shape**: A recommendation that must survive scrutiny, such as whether a business idea is worth pursuing, a launch plan, or a strategy memo. The evidence comes from different angles, and the risk is a draft that sounds convincing but would not survive an expert's questions.
**Example**: "Should we raise $2M and launch PawBox nationally?"

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `res-<lens>` | one per evidence angle. For a business idea: `res-users` (pm: user needs, wants and requirements) and `res-market` (business analyst: market, competitors, unit economics) | standard | 0 (the drafter researches) | 2 | 3 | background, in parallel, read-only | nothing |
| `drafter` | pm, or the lens closest to the decision | standard | 1 | 1 | 1 | after research | the proposal file |
| `skeptic` | the expert lens a hard-nosed reviewer of this proposal would bring (business analyst as an investor for a business idea, architect for a technical plan) | deep | 1 | 1 | 1 | after the first draft | nothing |

## Communication

**Topology**: independent research, then a write–review loop through the lead.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | each `res-*` | brief | at start | its angle, the sources assigned to it, and the output format: findings with a source for each claim, confidence, and open questions |
| `res-*` | lead | report | when done | findings |
| lead | `drafter` | brief | after research | the question, every research report verbatim, the path of the proposal file to write |
| `drafter` | lead | report | each round | the draft's path, its recommendation, and what changed since the last round |
| lead | `skeptic` | brief, then resume | each round | the draft's path and the source files. Round 1 asks it to find every reason the recommendation is wrong; later rounds also give the drafter's change list |
| `skeptic` | lead | report | each round | objections ranked **blocking** or **minor**, each with the evidence that would settle it, and a verdict: satisfied or not |
| lead | `drafter` | resume | when the skeptic is not satisfied | the objections the lead accepts, with the lead's ruling on any it disputes |

**Visibility**: researchers never see each other. The skeptic sees the draft and the sources, never the researchers' reports, so it checks the claims against the evidence itself. The drafter sees only the objections the lead relays.

**Loop limit**: 3 draft–review rounds. The loop ends early when the skeptic reports no blocking objections.

## Flow

1. The lead frames the question and the criteria for a good answer, and splits the sources between the researchers so each angle has its own evidence. Done when every source has an owner.
2. Researchers work in parallel. Done when all have reported.
3. Loop: the drafter writes or revises; the skeptic reviews. Done when the skeptic has no blocking objections, or after round 3.
4. The lead delivers the final proposal: the recommendation, the evidence behind it, the objections the skeptic still holds, and what would change the answer.

**Deliverable**: a written proposal. Chain into a build playbook only if the user asked for implementation.
