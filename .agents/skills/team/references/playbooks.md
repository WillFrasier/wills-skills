# Playbooks

Pick the playbook by the job's **shape**, meaning how the work decomposes. The shape decides whether a team helps at all and how its members should talk. **Size** (S/M/L) sets the headcount and the gates within the shape. Type modifiers add personas from [`personas.md`](personas.md). The evidence behind these rules is in [`research.md`](research.md).

## Rules every playbook obeys

1. **Sequential work goes to one agent.** If each step depends on the last (a tricky bug fix, a tightly coupled refactor), splitting it across agents makes results worse. Use extra agents to review the work, not to build it.
2. **Read-only work fans out freely.** Researchers, reviewers and hypothesis-testers can run in parallel and independently. Conflicting conclusions are cheap, because the lead adjudicates.
3. **Parallel writers need disjoint files and a frozen contract.** Two agents editing in parallel make conflicting implicit decisions. `contracts.md` and file ownership prevent that.
4. **Keep a checkpoint.** Every result passes through the lead or a verifier before it is built on. Unchecked agent output compounds errors.
5. **Keep links sparse.** Every edge between agents costs tokens and adds drift. Agents talk to the lead by default, and every other link is named at the plan gate with a reason.
6. **Spend to match value.** Multi-agent runs cost several times a solo run. A cheap or low-stakes job stays small, whatever its shape.

## Choosing a shape

Answer these questions in order and take the first match:

1. Is the deliverable a decision, a finding or a set of options rather than code? → **Research**, **Decision**, or **Design exploration**.
2. Is the cause unknown? → **Investigation**.
3. Is the deliverable a review of existing work? → **Audit**.
4. Is it the same change repeated across many places? → **Sweep**.
5. Does it split into parallel workstreams that need different expertise? → **Feature squad**.
6. Does it carry one risk dimension that needs a specialist's eye? → **Builder + critic**.
7. Otherwise → **Solo**.

A run may chain playbooks, for example Investigation to find the cause and then Builder + critic to fix it. Name the chain at the plan gate.

## Comms topologies

- **Solo**: one seat that reports to the lead.
- **Hub**: every seat talks only to the lead. Facts shared across seats live in `brief.md` and `contracts.md`, which only the lead edits.
- **Hub + pairs**: a hub where the lead names pairs at the plan gate. A pair may message each other directly, about their contract only, and sends the lead a one-line copy of each message. Contract changes still go through the lead. Pairs work only where the harness lets sub-agents address each other. Otherwise the lead relays.
- **Independent**: seats never see each other's work until the lead collects all results. This keeps their opinions diverse, so use it wherever you want independent judgment.
- **Rounds**: seats see each other's previous output in structured rounds that the lead runs, such as the arguments in a debate. Cap it at 2 or 3 rounds.

## The playbooks

### Solo

- **Shape**: sequential, tightly coupled, or small.
- **Seats**: one specialist with the type's lens.
- **Topology**: solo.
- **Flow**: brief, then build and self-validate, then the lead reviews, then the PR.
- **Size**: always one seat. At S the lead's review is the only gate. At M or L, add a code reviewer after the build, but never a second builder.
- **Example**: a colour change, a one-function bug, or a gnarly fix inside one module.

### Builder + critic

- **Shape**: one buildable unit with one dominant risk (security, UX, performance, or data integrity).
- **Seats**: a developer plus a critic chosen by the risk. Add the code reviewer at M or L.
- **Topology**: hub. The lead relays the critique, or loops the critic and builder directly for up to 3 rounds.
- **Flow**: the critic reviews the plan and contract, then the developer builds, then the critic reviews the diff. Fixes and re-review repeat until the critic passes the work or 3 rounds are used up.
- **Size**: S means the critic reviews the diff only. M adds the plan review. L adds QA, plus a second critic for a second risk dimension.
- **Example**: an auth refactor gets a developer with a security critic. A form with validation gets a developer with a UX critic.

### Feature squad

- **Shape**: parallel workstreams that need different expertise, such as UI, API and data.
- **Seats**:
  - Define: PM and architect, plus UX for user-facing work.
  - Build: one developer per workstream.
  - Verify: QA, code reviewer, and end user for user-facing work.
- **Topology**: hub + pairs, where the pairs are developers who share a contract boundary.
- **Flow**:
  1. **Define**, in parallel: the PM writes stories and scope, the architect drafts contracts and file ownership, and UX writes the screen spec. The lead merges these, then freezes the contracts.
  2. **Build**, in parallel: each developer works in its own worktree on files no one else owns.
  3. **Integrate**: the lead merges the work and gets it green.
  4. **Verify**, in parallel: the verify seats review the work, and findings go back to the owners.
- **Size**: M has 2 developers and skips the PM when scope is clear. L has 3 or 4 developers. If it would need more than 4, split the task into separate runs and propose the split at the plan gate.
- **Example**: team workspaces with invites.

### Investigation

- **Shape**: the cause is unknown, as with a production bug, a performance regression, or a flaky test.
- **Seats**: 2 to 4 investigators, each assigned a different hypothesis or area of the system. Then one fixer.
- **Topology**: independent while investigating. Then solo, or builder + critic, while fixing.
- **Flow**:
  1. The lead lists hypotheses from the symptoms.
  2. Investigators gather evidence for and against their hypothesis, read-only, with reproductions wherever possible.
  3. The lead adjudicates on the evidence.
  4. One fixer writes a failing test, then the fix.
- **Size**: S means the lead investigates alone, then goes Solo. M uses 2 investigators, and L uses 3 or 4.
- **Example**: "checkout got slow last Tuesday."

### Research

- **Shape**: broad questions with parallel sub-questions, such as a technology choice, how a library behaves, or a competitor scan.
- **Seats**: 3 to 5 researchers, each owning one sub-question. Use the business analyst or architect lens where it fits.
- **Topology**: independent.
- **Flow**: the lead splits the question. Each researcher returns findings with sources, and the lead synthesizes them, resolves conflicts, and flags any that remain.
- **Output**: a written finding, not a PR. Skip pipeline steps 6 and 7, and report instead.
- **Size**: S means the lead researches alone. M uses 3 researchers, and L uses 5.

### Design exploration

- **Shape**: an open-ended UI, UX or API design where the best answer comes from comparing options.
- **Seats**: 2 or 3 designers, each given a different direction, plus a judge (end user, or the UX designer as critic).
- **Topology**: independent, then the judge sees every option side by side.
- **Flow**:
  1. Designers produce options in parallel, as mocks, markup or specs.
  2. The judge scores them against the brief.
  3. The lead picks one, or blends them, and logs the reasoning.
  4. If the user asked for a build, chain into Builder + critic or Feature squad.
- **Size**: S uses 2 directions. L uses 3, plus a visual designer pass.

### Audit

- **Shape**: review existing code or a diff through several lenses.
- **Seats**: one reviewer per lens, such as security, UX, performance, test coverage, and code quality.
- **Topology**: independent.
- **Flow**: reviewers run in parallel, then the lead dedupes the findings, ranks them by severity, and verifies the top findings itself. If the user asked for fixes, chain into Sweep or Builder + critic.
- **Output**: a findings report, or a PR if fixes were requested.
- **Size**: the number of lenses scales with the risk the code carries.

### Sweep

- **Shape**: one recipe applied across many files, such as a codemod, an API migration, or renaming a pattern.
- **Seats**: the lead writes the recipe and proves it on one shard. Workers each take a disjoint shard, and a verifier checks the whole result.
- **Topology**: hub. The recipe is the contract.
- **Flow**: prove the recipe on one shard. Fan out shards to workers, each in its own worktree. Merge, then the verifier runs the full suite and spot-checks the shards.
- **Size**: one worker per roughly 20 to 50 files, with a cap of 4.

### Decision

- **Shape**: a real trade-off with no obvious answer, such as an architecture choice, a vendor, or a data model.
- **Seats**: two advocates, one per option (or three for three options), plus a judge persona, usually the architect.
- **Topology**: rounds. Advocates make their opening case, then rebut each other once, then the judge rules.
- **Output**: a decision record with the options, the arguments, the ruling, and what would change the ruling.
- **Escalation**: when the trade-off is genuinely controversial (proactive's judgment stop), the ruling becomes the lead's recommendation in a question to the user, not a final decision.

## Type modifiers

| Type | Adds |
|---|---|
| `ui` | UX designer as critic or in the Define phase. Visual designer when polish matters. End user at L. |
| `copy` | Copywriter. |
| `security` | Security critic. At S, the developer carries the security lens, and anything risky moves the job up to Builder + critic. |
| `backend` / `data` | Architect when a schema or public API changes. A migration hits the proactive stop for anything beyond a local database. |
| `infra` | Architect. CI and infrastructure changes beyond the task's scope hit a proactive stop. |
| `bug` | Failing test first. QA checks for nearby regressions. |
| `refactor` | Code reviewer at every size. QA confirms behavior is unchanged. |
| pricing, billing, metrics | Business analyst. |
