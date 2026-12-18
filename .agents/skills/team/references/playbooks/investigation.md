# Playbook: Investigation

**Shape**: The cause is unknown, as with a production bug, a performance regression, or a flaky test.
**Example**: "Checkout got slow last Tuesday."

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `inv-<hypothesis>` | developer, read-only, with the lens of the area it investigates (architect for data or performance, security for an incident, data scientist for an eval or metric that moved, release engineer for a deploy that broke) | deep | 0 (the lead investigates) | 2 | 3–4 | background, in parallel, no writes | nothing (scratch reproductions only, outside the repo) |
| fixer | chain to [`solo.md`](solo.md) or [`builder-critic.md`](builder-critic.md) | (per chained playbook) | | | | | |

## Communication

**Topology**: independent during the investigation, then whatever the fix playbook specifies.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | each `inv-*` | brief | at start | the symptoms, **one** hypothesis or area, the evidence standard, and read-only access to production |
| `inv-*` | lead | report | when done | evidence for and against, a reproduction or profile, and a confidence level |
| lead | one `inv-*` | resume | only to sharpen its scope | narrower questions. Never another investigator's findings |
| lead | fixer | brief | after adjudication | the winning hypothesis, the evidence, and a failing test to write first |

**Visibility**: investigators never see each other's hypotheses or findings, which keeps their judgment independent. Only the lead holds the full picture.

**Evidence standard**: each claim cites a log line, a query result, a profile, a commit, or a reproduction. Speculation is labeled as such.

## Flow

1. The lead lists hypotheses from the symptoms, one per investigator. Done when every hypothesis is distinct and testable.
2. Investigate in parallel. Done when every investigator has reported.
3. The lead adjudicates, writing a verdict and the evidence behind it into `brief.md`. If no hypothesis holds up, run one more round with new hypotheses, then escalate.
4. Fix through the chained playbook.

**Deliverable**: one PR whose description carries the evidence trail. If the user asked only for a diagnosis, the deliverable is a written finding.
