# Playbook: Design exploration

**Shape**: An open-ended UI, UX or API design, where the best answer comes from comparing options.
**Example**: A new onboarding flow, or the shape of a public API.

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `design-<direction>` | ux-designer (or architect, for an API) | standard | 2 | 2–3 | 3 | standing worktree, background, in parallel | its own mock or spec files in its worktree |
| `judge` | end-user (for UI) or architect (for an API) | deep | 1 | 1 | 1 | after all the designers report | nothing |
| `visual` | visual-designer | standard | – | – | 1 | after the pick | style notes |

## Communication

**Topology**: independent, then a judged comparison.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | each `design-*` | brief | at start | the shared brief plus **one distinct direction**, such as "minimal steps" or "guided tour" |
| `design-*` | lead | report | when done | its option, its rationale, the trade-offs, and file paths or screenshots |
| lead | `judge` | brief | after every designer reports | all the options side by side, unlabeled, with the brief's criteria |
| `judge` | lead | report | when done | a score for each option against each criterion, and a pick or blend |

**Visibility**: designers never see each other's options. The judge sees all of them, with no authorship.

## Flow

1. The lead defines 2 or 3 directions that differ enough to be worth comparing.
2. Designers work in parallel. Done when every option is complete.
3. The judge scores the options. The lead picks one or blends them and logs the reason under Decisions.
4. If the user asked for a build, chain into [`builder-critic.md`](builder-critic.md) or [`feature-squad.md`](feature-squad.md).

**Deliverable**: the chosen design with its rationale. If the run chains into a build, the deliverable is a PR.
