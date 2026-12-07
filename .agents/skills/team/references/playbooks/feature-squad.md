# Playbook: Feature squad

**Shape**: Parallel workstreams that need different expertise, such as UI, API and data. This is the least-evidenced playbook. If the work could fit Builder + critic instead, use that.
**Example**: Team workspaces with email invites.

## Seats

| Seat | Persona | Tier | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| `pm` | pm | standard | if scope is open | 1 | define | read-only | a spec section, proposed to the lead |
| `architect` | architect | deep | 1 | 1 | define | read-only | a draft of `contracts.md`, proposed to the lead |
| `ux` | ux-designer | standard | if UI is involved | if UI is involved | define, verify | read-only | a screen spec, proposed to the lead |
| `dev-<stream>` | developer | standard | 2 | 3–4 | build | standing worktree, background, in parallel | the files `contracts.md` assigns it |
| `qa` | qa | standard | 1 | 1 | verify | after integration | test files, if assigned |
| `end-user` | end-user | standard | – | if UI is involved | verify | after integration | nothing |
| `reviewer` | code-reviewer | deep | 1 | 1 | verify | after integration | nothing |

Type modifiers add seats, such as security or the business analyst. If the work needs more than 4 developers, split it into separate runs and propose the split at the team gate.

## Communication

**Topology**: independent during define, hub + pairs during build, independent during verify.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `pm`, `architect`, `ux` | brief | define, in parallel | the task, the brief, the repo map |
| `pm`, `architect`, `ux` | lead | report | define done | stories and scope / contracts and file split / screen spec |
| lead | (`brief.md`, `contracts.md`) | shared file | end of define | the merged spec and the **frozen** contracts |
| lead | each `dev-<stream>` | brief | build | its stream, files it owns, absolute paths to the shared files, its named peers |
| `dev-a` | `dev-b` (a named pair) | peer | during build | contract clarifications only, each logged to `log.md` |
| `dev-*` | lead | ping | during build | any question that changes the contract, scope, or files it doesn't own |
| lead | the affected `dev-*` | resume | after approving a contract change | the contract diff |
| `dev-*` | lead | report | stream done | worktree path, branch, SHA, evidence |
| lead | `qa`, `end-user`, `reviewer`, `ux` | brief | verify, in parallel | the integrated branch and acceptance criteria |
| verifiers | lead | report | verify done | findings |
| lead | the owning `dev-*` | resume | after triage | the findings for its files |

**Named pairs**: only developers who share a contract boundary, such as `dev-ui` ↔ `dev-api`. Spawn every developer, then resume each paired developer with its peer's agent id. If the developer agent type has no `SendMessage`, the lead relays peer messages. A pair may agree on a clarification. Any change to `contracts.md` goes to the lead first.

**Visibility**: define seats work blind to each other. Developers read the shared files and their own worktree. Verifiers read the integrated branch, and none of them sees another verifier's report.

## Flow

1. **Define** (parallel). Done when the lead has merged `brief.md` and frozen `contracts.md` with file ownership.
2. **Build** (parallel worktrees). Done when every `dev-*` has reported DONE with green validation in its worktree.
3. **Integrate** (lead). Merge the streams one at a time. Done when validation is green on the feature branch.
4. **Verify** (parallel). Done when every finding is fixed or rejected with a reason.
5. Ship per SKILL.md step D5.

**Deliverable**: one PR.
