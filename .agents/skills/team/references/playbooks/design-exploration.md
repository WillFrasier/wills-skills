# Playbook: Design exploration

**Shape**: An open-ended UI, UX or API design, where the best answer comes from comparing options.
**Example**: A new onboarding flow, or the shape of a public API.
**Domains**: code

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md`: the design system and the nearest existing screens or APIs |
| `design-<direction>` | ux-designer / architect | standard | 2 | 2–3 | 3 | build | parallel writers (worktree), background | its own mock or spec files in its worktree |
| `judge` | end-user / architect | deep | 1 | 1 | 1 | judge, conformance | fresh, after all the designers report | nothing |
| `visual` | visual-designer | standard | – | – | 1 | verify | after the pick | style notes |

Designers are ux-designer for UI and architect for an API; the judge is end-user for UI and architect for an API.

## Communication

**Topology**: independent, then a judged comparison.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | each `design-*` | brief | at start | the shared brief plus **one distinct direction**, such as "minimal steps" or "guided tour" |
| `design-*` | lead | report | when done | its option, its rationale, the trade-offs, and file paths or screenshots |
| lead | `judge` | brief | after every designer reports | all the options side by side, unlabeled, with the brief's criteria |
| `judge` | lead | report | when done | a score for each option against each criterion, and a pick or blend |

**Visibility**: designers never see each other's options. The judge sees all of them, with no authorship.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. The lead defines 2 or 3 directions that differ enough to be worth comparing.
2. Designers work in parallel. Done when every option is complete.
3. The fresh `judge` scores the options and runs **Conformance** (patterns.md): an option that breaks the design system in `conventions.md` says so. The lead picks one or blends them and logs the reason under Decisions.
4. If the user asked for a build, chain into [`builder-critic.md`](builder-critic.md) or [`feature-squad.md`](feature-squad.md).

**Deliverable**: the chosen design with its rationale. If the run chains into a build, the deliverable is a PR.
