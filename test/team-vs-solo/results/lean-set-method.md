# Lean playbook/persona set: how to decide (DS proposal + architect critique)

Status: proposal, not yet approved. Nothing cut.

## Data scientist

# How to decide the number of playbooks and personas

Decision this serves: the owner must decide which playbooks and personas stay in the skill. Both audits (4/8 and 7/12) are opinions. The number should fall out of a rule that is written before the data.

## Principle
Treat each playbook and persona as a model component. It stays only if it earns its place over the next-simpler alternative. The count is whatever survives. Neither the architect's nor my list is the starting point. Both are hypotheses for the rule to test.

## Step 0. Default state until evidence exists (now)
- Ship the evidenced core: solo, scoped-build, builder-critic, proposal. Personas: developer, code-reviewer, pm, qa, security, end-user, researcher.
- Everything else goes to `references/_probation/`, not deleted. The router sends its shapes to the nearest core playbook.
- Do not merge playbooks yet. Merging is itself an untested change. Test the merge as one of the arms below.

## Step 1. Routing coverage (cheap, local, no transcripts leave the machine)
- Sample 150 real asks from the owner's own history. The owner approved using their own messages; send nothing outside, and keep only counts and category labels.
- Label each ask with: the shape question that should catch it, size, and whether the answer is "none of the above". Two labelers (owner plus one pass from a different model family, run locally), 30 double-labeled, kappa at least 0.6 or fix the question wording first.
- Output: the share of asks per playbook, with Wilson 95% CI.
- With n=150, a playbook that catches 2% of asks has an interval of about 0.7–6%. Rule: a playbook catching under 3% of asks with an upper bound under 8% goes to probation unless it guards a hard failure (migration/deploy and release-engineer).
- This is the demand side. It settles shape overlap (Q1 vs Q3, Q0 vs Q6) by counting how often the labeled-correct playbook differs from the routed one. Cost is about 2 owner hours and under $2.

## Step 2. Keep rule (pre-registered, per playbook)
A playbook X is kept only if all hold on held-out tasks in its routed category (not tuned on):
1. Value: X beats the next-simpler alternative (solo for builds, a single researcher for read-only work) on the primary endpoint, paired by task. Margin is a gain of at least 1 hidden check of about 20 (5pp), and the paired 95% CI excludes 0. Or, if quality ties within a non-inferiority margin of -1 check, X must cost no more per accepted result.
2. Cost cap: cost per checks passed no more than 1.3x the alternative.
3. Routing: with the shape questions only, the lead routes at least 80% of its held-out asks to it (Step 1 gives the baseline).
4. Hard-failure gate (never averaged away): zero seeded-critical misses on the safety slice, e.g. a migration reaches production unreviewed.
Fail 1 and 2: prune or merge into the alternative. Fail 3 only: fix the question text, retest once.
Personas use the same rule via ablation: remove the seat from a playbook that includes it, and keep it only if its removal drops the seat-level outcome (bug recall, expectation recall, planted-flaw catch) by at least the margin.

## Step 3. Ablation and merge test
- For each kept or probation playbook, run arm X versus the next-simpler arm, on 8 held-out tasks times 2 reps, 16 pairs. With a paired SD of about 1.5 checks, 16 pairs gives about 80% power for a 1-check effect. Cost per pair is about $1.5–2, so about $25–32 per playbook.
- Test the architect's merges as arms: merged `build` with seats added by trigger versus the separate solo/builder-critic/scoped-build. If merged matches the separate ones within the margin at equal cost, take the merge. Fewer files at equal quality is the win.
- Do not run all 12 contrasts at once. Order by routing share from Step 1, largest first. Stop when the next playbook's share is under 3%.
- Pool multiple comparisons with Holm correction, or label the extras exploratory.

## Step 4. Complexity penalty (the model-selection view)
After Steps 2 and 3, rank candidates by quality gain per added component against a stated price. Price: one playbook or persona costs a fixed 0.5 check of quality gain (about 2.5pp) to keep, standing in for the maintenance, routing errors and tokens it adds. The owner sets that price once, before seeing results. The number kept then follows mechanically and moves only if the price moves. This is the AIC/BIC idea in plain form, and it replaces "the owner picks".

## Order of operations and cost
1. Step 0 now (no cost).
2. Step 1, one week, under $2.
3. Write the 8 held-out tasks with frozen checks (the main work); the same tasks serve the model-selection experiment.
4. Step 3 on the top 2–3 playbooks by demand, about $60–100 in total. Cap at $120.
5. Step 4 applied once, results written to `results/keep-rule.md`. A probation item returns when it passes the keep rule on its first run set.

## Caveats
- Hidden checks exist only for build tasks. Read-only playbooks (research, audit, decision, proposal) have no hidden-check equivalent. Score them with a planted-trap key (as in pawbox and checkout-ab), blind-graded by a model from another family, with human spot checks on 20%.
- Pawbox and checkout-ab sit near the ceiling. A case with headroom is needed before any read-only playbook can win or lose.
- Real asks are skewed to the owner's own work. Say so rather than claiming coverage of all users.

## Architect reply

# Architect reply to the data scientist's method

## Where I agree
- Write the keep rule before seeing any data. The count is whatever survives the rule, and neither of our lists is the starting point.
- Step 1 (routing coverage on real asks) is the cheapest and most useful step. It is the only honest way to settle whether the shape questions overlap.
- Keep the hard-failure gate and the complexity price set in advance. Release-engineer stays because it guards a hard failure.
- Test my merge as an arm, not as a decision taken up front.

## Where the method is wrong or impractical
1. **Moving files to a probation folder is an untested routing change.** The index's questions link to playbook files, and SKILL.md:103 says to read the chosen file. Moving a file means rewriting the questions so they "send it to the nearest core playbook". That rewrite changes routing for every arm, and nobody tests it. Probation should be a flag (`enabled: no`) plus a named fallback, with the question text left alone. Then the manifest can log `routed: X, ran: Y`, and Step 1's counts stay valid.
2. **"Next-simpler alternative" is defined for builds only.** Solo is the baseline for builder-critic and scoped-build. Nobody has said what the baseline is for:
   - investigation: one investigator, or the lead alone?
   - sweep: one solo dev with the recipe, or no recipe?
   - options: the lead writes both cases, which is already what happens at size S?
   - proposal: one drafter with no skeptic?
   - feature-squad: scoped-build?

   For personas, removing a seat needs a named fallback for who carries that lens: the dev, the lead, or nobody. Each playbook and each seat must declare its `simpler:` or `fallback:` in the file, or the ablation is undefined.
3. **Routing and quality are confounded.** If you turn a playbook off, its question routes somewhere else, so an end-to-end arm measures two changes at once. Measure two things separately:
   - (a) quality given the route, with the playbook forced (`--playbook`) and paired on the same task;
   - (b) routing accuracy, from Step 1 plus plain `/team` runs.

   The merge test has the same problem: it collapses Q6–Q8 into seat triggers. Log which triggers fired, or the result can't be read.
4. **The power estimate is too optimistic.** 8 tasks × 2 reps is not 16 independent pairs. Reps of the same task are correlated, so the effective n is close to 8. Use a confidence interval clustered by task and at least 10 tasks, or call the result exploratory.

## Structure that makes ablation a config change
- **Index table:** `| id | question | playbook | enabled | simpler |`.
- **Seats tables:** add a `trigger` column and a `fallback` column. Under this, solo, builder-critic and scoped-build become **presets** of one build playbook (sets of triggers), not three files. "Merged vs separate" stops being two codebases.
- **Personas index:** add an `enabled` column.
- **An arm file:** generalise `--seats` into `--arm <file>`, which can turn off playbooks, personas or triggers. This is generic, not task-specific, so it fits the design rule.
- **`status.py` records:** the arm id, the routed and the run playbook, the triggers that fired, the disabled seats that fell back, and each seat's tier and signals.

## Converged proposal
1. **Now:** restructure only, with no change to what the skill does (the columns above, presets, the arm file). Unit-test that every preset reproduces today's seats.
2. **Default arm:** the data scientist's evidenced core (solo, scoped-build and builder-critic presets, plus proposal), with release-engineer enabled as a guard. Everything else is `enabled: no` with a fallback written down, not deleted.
3. **Step 1:** label the asks against both question lists, today's and my 7-question list. This measures overlap and which list routes better.
4. **Keep rule:** as the data scientist wrote it, with clustered confidence intervals, a stated `simpler:` for each contrast, and forced routing for the quality estimate.
5. **Merge test:** compare the presets against my merged triggers, at equal cost.
6. **Price:** the owner sets it once, before results. The count then follows mechanically.
