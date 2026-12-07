# Playbook: Decision

**Shape**: A real trade-off with no obvious answer, such as an architecture choice, a vendor, or a data model.
**Example**: "Postgres row-level security or app-level tenancy checks?"

## Seats

| Seat | Persona | Tier | Count | Spawn | Owns |
|---|---|---|---|---|---|
| `advocate-<option>` | the lens that fits the option (architect, security, business analyst) | deep | one per option, 2–3 | background, in parallel | nothing |
| `judge` | architect, or the persona closest to the decision's main risk | deep | 1 | after the rounds | nothing |

Size changes depth, not headcount. At S, the lead writes both cases itself. At L, the advocates may build a small spike to back their case.

## Communication

**Topology**: rounds, capped at 2.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | each `advocate-*` | brief | round 1 | the decision, the criteria, and its option to argue for at full strength |
| `advocate-*` | lead | report | round 1 | its case, with evidence |
| lead | each `advocate-*` | resume | round 2 | the opposing case(s), verbatim |
| `advocate-*` | lead | report | round 2 | a rebuttal, plus any concessions |
| lead | `judge` | brief | after round 2 | every case and rebuttal, plus the criteria |
| `judge` | lead | report | when done | a ruling, the reasoning for each criterion, and what would change the ruling |

**Visibility**: advocates see each other only through what the lead relays in round 2. The judge sees everything.

## Flow

1. The lead frames the decision: the options, the criteria, and the constraints.
2. Round 1, then round 2.
3. The judge rules. The lead writes a decision record covering the options, the arguments, the ruling, and its reversal triggers.
4. If the trade-off is genuinely controversial (proactive's judgment stop), the ruling becomes the lead's recommendation in one question to the user.

**Deliverable**: a decision record. Chain into a build playbook if the user asked for implementation.
