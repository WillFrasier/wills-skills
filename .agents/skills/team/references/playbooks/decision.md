# Playbook: Decision

**Shape**: A real trade-off with no obvious answer, such as an architecture choice, a vendor, or a data model.
**Example**: "Postgres row-level security or app-level tenancy checks?"
**Domains**: code, research, ops

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md`: past decision records, the constraints already set |
| `advocate-<option>` | architect / security / business-analyst | deep | 2–3 | 2–3 | 2–3 | judge | background, in parallel | nothing |
| `judge` | architect / security / business-analyst | deep | 1 | 1 | 1 | judge, conformance | fresh, after the rounds | nothing |

One advocate per option, each with the lens that fits it. The judge takes the lens closest to the decision's main risk, and checks the ruling against the constraints `conventions.md` lists. Size changes depth, not headcount: at S, one round; at L, the advocates may build a small spike to back their case.

## Communication

**Topology**: rounds, capped at 2.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | each `advocate-*` | brief | round 1 | the decision, the criteria, and its option to argue for at full strength |
| `advocate-*` | lead | report | round 1 | its case, with evidence |
| lead | each `advocate-*` | resume | round 2 | the opposing case(s), verbatim |
| `advocate-*` | lead | report | round 2 | a rebuttal, plus any concessions |
| lead | `judge` | brief | after round 2 | every case and rebuttal, plus the criteria |
| `judge` | lead | report | when done | a ruling, the reasoning for each criterion, and what would change the ruling |

**Visibility**: advocates see each other only through what the lead relays in round 2. The judge sees everything.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. The lead frames the decision: the options, the criteria, and the constraints.
2. Round 1, then round 2.
3. The fresh `judge` rules and runs **Conformance** (patterns.md): the ruling must fit the constraints `conventions.md` lists. The lead writes a decision record covering the options, the arguments, the ruling, and its reversal triggers.
4. If the trade-off is genuinely controversial (proactive's judgment stop), the ruling becomes the lead's recommendation in one question to the user.

**Deliverable**: a decision record. Chain into a build playbook if the user asked for implementation.
