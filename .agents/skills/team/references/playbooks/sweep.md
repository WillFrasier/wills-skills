# Playbook: Sweep

**Shape**: One recipe applied across many files, such as a codemod, an API migration, or a pattern rename.
**Example**: "Migrate every `moment` call to `date-fns`."

## Seats

| Seat | Persona | Tier | S | M | L | Spawn | Owns |
|---|---|---|---|---|---|---|---|
| lead | (the lead) | (the lead) | proves the recipe on one shard | | | | `recipe.md` |
| `sweep-<n>` | developer | light | 1 | 2–3 | 4 | standing worktree, background, in parallel | one disjoint shard (a list of files) |
| `verifier` | qa | standard | – | 1 | 1 | after merge | nothing |

Plan for roughly one worker per 20–50 files, with a cap of 4.

## Communication

**Topology**: hub. The recipe is the contract.

| From | To | Channel | When | Payload |
|---|---|---|---|---|
| lead | (`recipe.md`) | shared file | before the fan-out | the exact transformation, a before/after example from the proven shard, edge cases, and what to do when a file doesn't fit |
| lead | each `sweep-*` | brief | fan-out | its shard's file list and the absolute path to `recipe.md` |
| `sweep-*` | lead | ping | during the run | a file that doesn't fit the recipe. The worker skips it and keeps going |
| lead | all `sweep-*` | resume | if the recipe changes | the recipe diff. Each worker re-applies it to files it already touched |
| `sweep-*` | lead | report | when done | worktree, branch, SHA, the files it changed, and the files it skipped with reasons |
| lead | `verifier` | brief | after merge | the whole diff, `recipe.md`, and the list of skipped files |

**Visibility**: each worker reads `recipe.md` and its own shard. No peer links.

## Flow

1. The lead writes the recipe and proves it on one shard. Done when that shard is green.
2. Fan out in parallel. Done when every worker has reported.
3. The lead merges the shards, then handles the skipped files itself or chains to [`solo.md`](solo.md).
4. The verifier runs the full suite and spot-checks each shard.
5. Ship per SKILL.md step D5.

**Deliverable**: one PR.
