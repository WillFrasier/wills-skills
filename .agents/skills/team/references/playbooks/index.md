# Playbooks index

Pick the playbook by the job's **shape**, meaning how the work decomposes. The shape decides whether a team helps at all, which seats to create, and how they communicate. **Size** (S/M/L) sets the headcount and the gates inside the playbook.

The lead reads this index down to **Rules every playbook obeys** (`sed -n '1,/^## Rules every/p'`), chooses a playbook, then reads **only** that playbook's file, plus the next one if you chain. The sections from Rules on are reference: read one only when a step names it. The evidence behind these rules is in [`../research.md`](../research.md).

## Choosing a shape

Answer the questions in order and take the first match. Then read the chosen playbook's file before the gate, every time, even for Solo.

0. Does the task write a migration, deploy, or change production config? Then [`builder-critic.md`](builder-critic.md) with the release engineer as critic (`--persona critic=release-engineer`), at any size. This question comes first because a broken migration or deploy costs more than any other mistake.
1. Is the deliverable a decision, a finding, a recommendation, or a set of options rather than code? Then pick [`research.md`](research.md) for a broad question, [`decision.md`](decision.md) to choose between named options, [`proposal.md`](proposal.md) for a recommendation that must survive expert scrutiny (is this idea worth pursuing, a launch plan), or [`design-exploration.md`](design-exploration.md) for options.
2. Is the cause unknown? Then pick [`investigation.md`](investigation.md).
3. Is the deliverable a review of existing work? Then pick [`audit.md`](audit.md).
4. Is it the same change repeated across many places? Then pick [`sweep.md`](sweep.md).
5. Does it split into parallel workstreams that need different expertise? Then pick [`feature-squad.md`](feature-squad.md).
6. Is the ask **underspecified**? Test it: to start building, would you have to write acceptance criteria the user didn't give, or make product choices they would want a say in? A new page, endpoint, command or feature named in a sentence almost always fails this test, even when the repo makes the build look easy: an easy build is not the same as a known result. Then pick [`scoped-build.md`](scoped-build.md). A precise change ("make the button green", "rename X to Y", a bug with a known fix) passes the test and goes on. Judge by the ask's shape, never by a list of features it ought to have.
7. Does it have one dominant risk that needs a specialist's eye? Then pick [`builder-critic.md`](builder-critic.md).
8. Otherwise, pick [`solo.md`](solo.md).

A run may chain playbooks, for example Investigation to find the cause and then Builder + critic to fix it. Name the chain at the team gate, with the number of the question that matched.

Playbooks share reusable phases in [`patterns.md`](patterns.md): **Conventions** (learn how this repo already does this kind of work, scoped to the change) and **Conformance** (a fresh seat checks the result against those conventions before hand-off), which every playbook runs; **Try-out** (someone uses the finished change the way its real user would), when people use the change on screen; **Define** (scope an underspecified ask into checkable asks and expectations) and **Sign-off** (a fresh PM confirms each one is done where the user will look), which some run. Read patterns.md once a playbook is chosen.

## Enabled playbooks

After a question matches, look its playbook up here. When the playbook is off, here or in the run's arm file (SKILL.md, `--arm`), run its **simpler** playbook instead, and follow that one's row the same way until you reach one that is on. The plan line then reads `playbook <ran> · routed <matched>`. Question 0's release-risk run always goes ahead: `enabled` never turns it off. Every playbook is on unless an arm file turns it off. The column exists so an experiment can drop one with no edits.

| Playbook | Enabled | Simpler |
|---|---|---|
| solo | yes | – |
| builder-critic | yes | solo |
| scoped-build | yes | solo |
| feature-squad | yes | scoped-build |
| sweep | yes | solo |
| investigation | yes | solo |
| audit | yes | solo |
| research | yes | solo |
| decision | yes | research |
| proposal | yes | research |
| design-exploration | yes | solo |

## Type modifiers

Apply these on top of any playbook. Each one adds seats and their links, as defined in the persona files.

| Type | Adds |
|---|---|
| `ui` | End user at size M and L, for Try-out (patterns.md): the playbook's own row seats it. UX designer, as critic or in the define phase, only when the layout or flow is still to be designed; a user who already described the flow has designed it. Visual designer when polish matters. |
| `copy` | copywriter |
| `security` | Security critic. At size S, the developer carries the security lens, and anything risky moves the work up to Builder + critic. |
| `backend` / `data` | Architect when a schema or public API changes. Release engineer for a migration: it dry-runs on a non-production database and writes the rollback, and anything against production hits proactive's stop. |
| `infra` / deploy | Release engineer, plus the architect for a new service. CI or infrastructure changes beyond the task's scope hit proactive's stop. |
| `bug` | A failing test comes first. QA checks for regressions nearby. |
| `refactor` | Code reviewer at every size. QA confirms behaviour is unchanged. |
| pricing, billing, metrics | business analyst |
| eval, experiment, model or prompt comparison | data scientist |
| facts from outside the repo (library, API, vendor, standard) | researcher |

An added reviewer seat connects to the lead by brief, report and resume. It reads the diff and the shared files, and nothing else.

## Model and effort

Each seat in a playbook's Seats table has a base **tier**. The tier maps to the `model` and `effort` the lead passes to the Agent tool. This table is the only place the mapping lives; edit it to retune every playbook at once.

| Tier | Model | Effort | Default for |
|---|---|---|---|
| **deep** | `sonnet` | `high` | judgment seats whose mistakes are costly or invisible: critics, security, architect, code reviewer, release engineer, data scientist, investigators, judges, advocates |
| **standard** | `sonnet` | `medium` | builders and most specialists: developers, QA, UX, PM, researchers, designers |
| **light** | `haiku` | `low` | search and lookups (the researcher as scout), and mechanical work against a proven recipe (sweep workers) |

Seats decide what they can, consult experts, and ask the lead mid-run (protocol.md, Answer ladder). Use `opus`, `fable` or `max` for a seat only when the user asks for them or edits this table.

**Signals.** Start from the playbook's base tier for the seat. Check every signal below against the seat's own slice, the down signals as carefully as the up ones, and list the ids that apply. Each U moves the seat up one tier and each D moves it down one; they cancel. `scripts/tier.py <base> <ids> --persona <persona> --seat <label>` does the arithmetic and prints the tier, model and effort to use. It reads this section, so this section is the only place the values live.
 A signal that rests on an earlier phase's result, such as D3 after Define, is checked when that seat is spawned, not at the gate: run `tier.py` again then, and update the seat's roster row before the spawn.

- **U1** The codebase is large or unfamiliar: no AGENTS.md or CLAUDE.md, inconsistent patterns, or the seat must read across many modules.
- **U2** Tests are weak or absent where the seat works, so it can't verify its own output.
- **U3** Auth, money, migrations, PII or a public API are in the seat's scope.
- **U4** The design is novel: no existing pattern in the repo to copy.
- **U5** The ask is underspecified and the seat runs Define or Sign-off (patterns.md).
- **D1** The recipe is proven on a shard, or the change copies an existing pattern exactly.
- **D2** Strong tests cover the seat's files, so mistakes are caught cheaply.
- **D3** Define froze the plan and every `build` row is checkable, so a builder works to a fixed list and Sign-off catches misses.
- **D4** The edits are mechanical (renames, copy, config values).

**Floors.** `standard` for code-reviewer, security, release-engineer and critic. A floor applies when the seat's persona or its label matches, so a `critic` seat holds at `standard` whatever persona fills it. Past the top tier a seat keeps the top model and raises effort one step per extra U, to `xhigh` at most. The gate's "Why this tier" column shows the base and the ids, for example `standard −D3 → light`, or `playbook default` when none apply.

## Rules every playbook obeys

1. **Sequential work goes to one agent.** When each step depends on the last, extra agents review the work but never split the build.
2. **Read-only work fans out freely.** Researchers, reviewers and investigators can run in parallel and independently, and the lead adjudicates between them.
3. **Parallel writers need disjoint files and a frozen contract.** Each writer owns its own files and builds against a contract that doesn't change without the lead.
4. **Keep a checkpoint.** Every result passes through the lead or a verifier before anything is built on it.
5. **Keep links sparse.** Each playbook's Communication table lists every communication path it allows. Any path outside the table is relayed through the lead, except **consult**, which every playbook allows.
6. **Spend to match value.** Cheap or low-stakes jobs stay small, whatever their shape.

## Seats table schema

Every playbook's Seats table has these columns, and `scripts/start.py` reads it, so keep to the schema:

`| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |`

- **Seat**: the label, in backticks. `<x>` in a label (`dev-<stream>`) is filled per seat: by name with `--count`, or numbered.
- **Persona**: one persona from the personas index, or a choice `a / b / c`, which the lead makes with `--persona <label>=<name>` and says why at the gate. The playbook's prose under the table says how to choose.
- **Tier**: `deep`, `standard` or `light` (Model and effort, above).
- **S, M, L**: how many seats of this row at that size: a number; `–` for none; a range `2–3` (the lead picks with `--count <label>=<n>`); or `if <condition>` (the lead decides with `--set <label>=yes|no`).
- **Phase**: which steps of the Flow the seat runs. `conventions` and `conformance` are patterns.md's; every playbook seats both at every size it runs, and the conformance seat is spawned fresh.
- **Spawn**: when and how the seat starts (first, after a step, in parallel, fresh, read-only, writes).
- **Owns**: what the seat may write. Explanations go in prose below the table, never in a cell.

## Channels

Playbooks specify communication with these channels. Each one carries one kind of traffic.

| Channel | Direction | Mechanism | Carries |
|---|---|---|---|
| **brief** | lead → seat | the seat spec plus a task or ask message (templates in [`../protocol.md`](../protocol.md)) | task, lens, acceptance criteria, ownership, absolute paths to shared files |
| **report** | seat → lead | the seat ends its turn with `STATUS: DONE / QUESTION / BLOCKED` | results, questions, blockers, evidence |
| **ping** | seat → lead, mid-run | `SendMessage` to `main` (the lead's address); the seat keeps working. Where the agent type lacks `SendMessage`, use **report** | a question the seat can keep working around |
| **resume** | lead → seat | `SendMessage` to the seat's agent id from `roster.md` | answers, findings to fix, contract diffs, the next round's inputs |
| **shared file** | lead writes, seats read | `brief.md`, `contracts.md`, `recipe.md` at absolute paths | decisions and interfaces every seat must honor |
| **peer** | seat ↔ named seat | `SendMessage` to the peer's agent id. Ids exist only after spawn, so the lead spawns both seats, then resumes each with its peer's id. If a seat's agent type has no `SendMessage`, the lead relays by ping and resume | contract clarifications only. The sender appends one line per message to `<team folder>/log.md` |
| **consult** | any seat → any expert seat | `SendMessage` to the expert's agent id from `roster.md`, in the consult format ([`../protocol.md`](../protocol.md), Consults); the answer comes back the same way. At most 3 per seat per task | a question inside the asker's slice that another lens answers. Never scope or contract changes. The expert logs one line per answer |

## Topologies

These are the building blocks the playbooks compose:

- **Solo**: one seat, connected to the lead by brief, report and resume.
- **Hub**: every seat connects only to the lead. Facts that cross seats travel by shared file.
- **Hub + pairs**: a hub, plus **peer** links between pairs the lead names at the team gate.
- **Independent**: seats never see each other's work. The lead collects every report before revealing anything to anyone.
- **Rounds**: the lead passes each seat the others' previous output by **resume**, in a fixed number of rounds.

## Where seats work

**In place** is the default. Code seats work in the lead's checkout on the task's feature branch and commit there, one writer at a time. Read-only seats run beside them freely. There is nothing to merge, and nothing to install.

**Worktree mode** applies when the user passes `--worktree`, or when the playbook's Spawn column says **parallel writers** (feature squad, design exploration, sweep). The gate says which and why. Each code seat then works in a **standing worktree** that the lead creates at assemble, not in the Agent tool's built-in isolation (which removes an unchanged worktree, so it can vanish between tasks):

```
git worktree add <repo parent>/<repo>-team-<slug>-<label> -b team/<slug>/<label>
```

After creating it, the lead installs its dependencies the way the repo does. The worktree lives until the seat is dropped or the team disbands. At each dispatch the seat resets it to the task's feature branch, after the lead has merged or discarded the seat's previous work.
