# Playbooks

Size sets the shape: headcount, comms topology, parallelism and gates. Type sets which personas from [`personas.md`](personas.md) fill the seats. Pick the playbook for the size, then apply the type modifiers. Adjust when a case calls for it, and record the deviation at the plan gate.

## Comms topologies

- **Solo**: a single seat reports to the lead. There is no shared file beyond the brief.
- **Hub**: every seat talks only to the lead. Facts that cross seats live in lead-owned `brief.md` and `contracts.md`, and seats read those files instead of asking each other. Every decision is visible to the lead and logged in one place.
- **Hub + pairs**: the same as hub, but the lead names pairs at the plan gate (for example, `dev-ui` ↔ `dev-api`) who may message each other directly, about the contract only. Each message to a peer carries a one-line copy sent to the lead. Only the lead edits `contracts.md`, so a pair that agrees on a change proposes it to the lead and starts building against it once the lead approves. Peer messaging needs a harness where sub-agents can address each other by name (`SendMessage`). Where that isn't available, the lead relays.

## S: solo

- **Roster**: one specialist matched to the type: a developer carrying the type's lens (UX for `ui`, security for `security`, and so on), or one read-only persona for `research`.
- **Topology**: solo.
- **Flow**: brief → the specialist builds and self-validates → the lead reviews the diff → PR.
- **Gates**: the plan gate, plus the lead's review.
- **Example**: changing a button colour gets one developer with the UX lens, which checks contrast and the design tokens.

## M: pair

- **Roster**: one developer plus one specialist reviewer chosen by risk. Add a third seat only for a second risk dimension.
- **Topology**: hub.
- **Flow**: the specialist reviews the plan and the contracts (the lead seeds `contracts.md`) → the developer builds → the specialist reviews the diff → the developer fixes → the code reviewer runs → PR.
- **Gates**: the plan gate, the specialist's sign-off, the code reviewer, and QA when behaviour changes.
- **Example**: an auth refactor gets a developer and a security seat. Security reviews the token and session design before the build and the diff after it.

## L: squad

- **Roster**: a PM and an architect up front. A UX designer and an end user for user-facing work. Two to four developers, one per workstream. Then QA and the code reviewer. Security, the business analyst, the visual designer and the copywriter join through the type modifiers.
- **Topology**: hub + pairs, where the pairs are developers who share a contract boundary.
- **Flow**:
  1. **Define**, in parallel: the PM writes stories and scope, the architect drafts contracts and the workstream split, and UX writes the screen spec. The lead merges all three into `brief.md` and `contracts.md`.
  2. **Build**, in parallel: one developer per workstream, each in its own worktree, owning disjoint files. The lead works the inbox.
  3. **Integrate**: the lead merges the worktrees into the feature branch and gets validation green.
  4. **Verify**, in parallel: QA, the end user, the code reviewer, plus any type-modifier reviewers. Findings go back to the owning developer.
- **Gates**: the plan gate, contracts frozen before the build starts, green validation, and sign-off from every reviewer seat.
- **Cap**: four developers. More than that means the task should be split into separate runs. Propose the split at the plan gate.

## Type modifiers

| Type | Add or swap |
|---|---|
| `ui` | UX designer (M and L), visual designer when polish matters, end user (L) |
| `copy` | copywriter |
| `security` | security seat at every size from M up. At S, the developer carries the security lens and the lead escalates to M if anything is risky |
| `backend` / `data` | architect when a schema or public API changes. A data migration triggers the proactive stop before it runs anywhere but local |
| `infra` | architect. CI and infrastructure changes beyond the task's scope hit a proactive stop |
| `bug` | the developer writes the failing test first, and QA verifies the fix along with nearby regressions |
| `feature` | PM when scope is open |
| `refactor` | code reviewer on every size. QA checks that behaviour is unchanged |
| `research` | read-only seats only (architect, business analyst, PM). The output is a written finding instead of a PR. Skip steps 6 and 7 of the pipeline and report instead |
| pricing, billing, metrics | business analyst |
