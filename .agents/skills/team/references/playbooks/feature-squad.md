# Playbook: Feature squad

**Shape**: Parallel workstreams that need different expertise, such as UI, API and data. This is the least-evidenced playbook. If the work could fit Builder + critic instead, use that.
**Example**: Team workspaces with email invites.
**Domains**: code

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | – | 1 | 1 | conventions | first, read-only | `conventions.md` (patterns.md, Conventions) |
| `pm` | pm | standard | – | if scope is open | 1 | define, sign-off | read-only; fresh for sign-off | a spec section, proposed to the lead; `expectations/task-<n>.md` |
| `architect` | architect | deep | – | 1 | 1 | define | read-only | a draft of `contracts.md`, proposed to the lead |
| `ux` | ux-designer | standard | – | if UI is involved | if UI is involved | define, verify | read-only | a screen spec, proposed to the lead |
| `dev-<stream>` | developer | standard | – | 2 | 3–4 | build | parallel writers (worktree), background | the files `contracts.md` assigns it |
| `qa` | qa | standard | – | 1 | 1 | verify | after integration | test files, if assigned |
| `end-user` | end-user | standard | – | if people use the change on screen | if people use the change on screen | try-out | fresh, after integration | nothing |
| `reviewer` | code-reviewer | deep | – | 1 | 1 | verify, conformance | fresh, after integration | nothing |

Type modifiers add seats, such as security or the business analyst. If the work needs more than 4 developers, split it into separate runs and propose the split at the team gate.

## Communication

**Topology**: independent during define, hub + pairs during build, independent during verify.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | `pm`, `architect`, `ux` | brief | define, in parallel | the task, the brief, the repo map |
| `pm`, `architect`, `ux` | lead | report | define done | stories and scope / contracts and file split / screen spec |
| lead | (`brief.md`, `contracts.md`) | shared file | end of define | the merged spec and the **frozen** contracts |
| lead | each `dev-<stream>` | brief | build | its stream, files it owns, absolute paths to the shared files, its named peers |
| `dev-a` | `dev-b` (a named pair) | peer | during build | contract clarifications only, each logged to `log.md` |
| `dev-*` | lead | ping | during build | any question that changes the contract, scope, or files it doesn't own |
| lead | the affected `dev-*` | resume | after approving a contract change | the contract diff |
| `dev-*` | lead | report | stream done | worktree path, branch, SHA, evidence |
| lead | `end-user` | brief | after integration | the address, who the user is, their goal in the user's words (patterns.md, Try-out) |
| `end-user` | lead | report | when done | what they did, saw and got stuck on |
| lead | `qa`, `reviewer`, `ux` | brief | verify, in parallel | the integrated branch and acceptance criteria |
| verifiers | lead | report | verify done | findings |
| lead | the owning `dev-*` | resume | after triage | the findings for its files |
| lead | `pm` (fresh) | brief | after verify findings are fixed | run Sign-off (patterns.md) on the integrated branch |
| `pm` | lead | report | sign-off done | `signed off: <met>/<n>`, unmet rows |

**Named pairs**: only developers who share a contract boundary, such as `dev-ui` ↔ `dev-api`. Spawn every developer, then resume each paired developer with its peer's agent id. If the developer agent type has no `SendMessage`, the lead relays peer messages. A pair may agree on a clarification. Any change to `contracts.md` goes to the lead first.

**Visibility**: define seats work blind to each other. Developers read the shared files and their own worktree. Verifiers read the integrated branch, and none of them sees another verifier's report.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. **Define** (parallel). The pm runs Define (patterns.md). Done when the lead has merged `brief.md`, frozen `contracts.md` with file ownership, and given each stream its `build` rows.
2. **Build** (parallel worktrees). Done when every `dev-*` has reported DONE with green validation in its worktree.
3. **Integrate** (lead). Merge the streams one at a time. Done when validation is green on the feature branch.
4. **Verify** and **Conformance** (parallel): a fresh `reviewer` checks the integrated diff against `conventions.md`, and `end-user` runs **Try-out** (patterns.md) when the change is used on screen. Done when every finding is fixed or rejected with a reason.
5. **Sign-off** (patterns.md), when a pm is seated: a fresh pm checks every `build` row on the integrated branch.
6. Ship per SKILL.md step D5.

**Deliverable**: one PR.
