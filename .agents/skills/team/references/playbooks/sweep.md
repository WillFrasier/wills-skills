# Playbook: Sweep

**Shape**: One recipe applied across many files, such as a codemod, an API migration, or a pattern rename.
**Example**: "Migrate every `moment` call to `date-fns`."
**Domains**: code

## Seats

| Seat | Persona | Tier | S | M | L | Phase | Spawn | Owns |
|---|---|---|---|---|---|---|---|---|
| `scout` | researcher | light | 1 | 1 | 1 | conventions | first, read-only | `conventions.md` (patterns.md, Conventions) |
| `recipe` | developer | standard | 1 | 1 | 1 | build | writes, first, foreground | one proving shard; drafts `recipe.md`, which the lead freezes |
| `sweep-<n>` | developer | light | – | 2–3 | 4 | build | parallel writers (worktree), background, after the recipe is frozen | one disjoint shard (a list of files) |
| `verifier` | qa | standard | 1 | 1 | 1 | verify, conformance | fresh, after merge | nothing |

At S, `recipe` applies the frozen recipe to every file itself. Plan for roughly one worker per 20–50 files, with a cap of 4.

## Communication

**Topology**: hub. The recipe is the contract.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | `scout` | brief | first | the task and its scope |
| `scout` | lead | report | when done | the path to `conventions.md` |
| lead | (`recipe.md`) | shared file | before the fan-out | the exact transformation, a before/after example from the proven shard, edge cases, and what to do when a file doesn't fit |
| lead | each `sweep-*` | brief | fan-out | its shard's file list and the absolute path to `recipe.md` |
| `sweep-*` | lead | ping | during the run | a file that doesn't fit the recipe. The worker skips it and keeps going |
| lead | all `sweep-*` | resume | if the recipe changes | the recipe diff. Each worker re-applies it to files it already touched |
| `sweep-*` | lead | report | when done | worktree, branch, SHA, the files it changed, and the files it skipped with reasons |
| lead | `verifier` | brief | after merge | the whole diff, `recipe.md`, and the list of skipped files |

**Visibility**: each worker reads `recipe.md` and its own shard. No peer links.

## Flow

0. **Conventions** (patterns.md): `scout` writes `conventions.md`. Done when it exists; every later brief carries its path.
1. `recipe` drafts the recipe from `conventions.md` and proves it on one shard; the lead freezes it into `recipe.md`. Done when that shard is green.
2. At M/L, fan the `sweep-*` workers out in parallel; at S, `recipe` applies it to every file. Done when every shard has reported.
3. The lead merges the shards, and sends the skipped files back to `recipe`, or chains them to [`solo.md`](solo.md).
4. **Conformance** (patterns.md): the fresh `verifier` runs the full suite and spot-checks each shard against `recipe.md` and `conventions.md`.
5. Ship per SKILL.md step D5.

**Deliverable**: one PR.
