# Playbook: Investigation

**Shape**: The cause is unknown, as with a production bug, a performance regression, or a flaky test.
**Example**: "Checkout got slow last Tuesday."
**Domains**: code, ops

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md`: prior incidents, runbooks, the area's owner |
| `inv-<hypothesis>` | developer / architect / security / data-scientist / release-engineer | deep | 1 | 2 | 3–4 | investigate | background, in parallel, read-only | nothing (scratch reproductions only, outside the repo) |
| `checker` | code-reviewer / researcher | standard | 1 | 1 | 1 | conformance | fresh, after the lead's verdict | nothing |

**Picking a lens**: each investigator spawns read-only and takes the lens of the area it investigates: architect for data or performance, security for an incident, data-scientist for an eval or metric that moved, release-engineer for a deploy that broke, developer otherwise. `checker` confirms the verdict meets the evidence standard and reproduces, before any fix builds on it. The fix runs through a chained playbook ([`solo.md`](solo.md) or [`builder-critic.md`](builder-critic.md)), with its own seats.

## Communication

**Topology**: independent during the investigation, then whatever the fix playbook specifies.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | each `inv-*` | brief | at start | the symptoms, **one** hypothesis or area, the evidence standard, and read-only access to production |
| `inv-*` | lead | report | when done | evidence for and against, a reproduction or profile, and a confidence level |
| lead | one `inv-*` | resume | only to sharpen its scope | narrower questions. Never another investigator's findings |
| lead | fixer | brief | after adjudication | the winning hypothesis, the evidence, and a failing test to write first |

**Visibility**: investigators never see each other's hypotheses or findings, which keeps their judgment independent. Only the lead holds the full picture.

**Evidence standard**: each claim cites a log line, a query result, a profile, a commit, or a reproduction. Speculation is labeled as such.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. The lead lists hypotheses from the symptoms, one per investigator. Done when every hypothesis is distinct and testable.
2. Investigate in parallel. Done when every investigator has reported.
3. The lead adjudicates, writing a verdict and the evidence behind it into `brief.md`. If no hypothesis holds up, run one more round with new hypotheses, then escalate.
4. **Conformance** (patterns.md): a fresh `checker` reproduces the verdict and checks it against the evidence standard and `conventions.md`. A verdict that fails goes back to step 3.
5. Fix through the chained playbook.

**Deliverable**: one PR whose description carries the evidence trail. If the user asked only for a diagnosis, the deliverable is a written finding.
