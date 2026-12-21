# h01 single head-to-head: solo vs /team (2026-12-20)

Written before the runs.

**Core hypothesis:** expert agents absorb the basic follow-ups the user would otherwise send. Cheap models on expert seats offset the cost of running several agents.

**Prediction for this run:**
- **Follow-ups:** /team (arm T, plain `/team --go`) reaches done in fewer follow-up rounds than solo (arm S). Solo missed one inferable capability in 2 of 2 first attempts.
- **Skill choice:** the skill picks a build playbook with at least one non-builder expert seat. At least one seat runs on a model smaller than Sonnet.
- **Cost:** team costs at most 1.5× solo over the whole loop.

**Setup:** task h01 (Shelf), rep 3 for each arm, up to 8 rounds, 2 complaints per round.

**What one run can and can't show:** n=1 per arm is a demonstration, not proof. A clear result (for example, team done in round 1 and solo needing 3 or more rounds) supports the hypothesis. A tie or a loss counts against it.

## Result

| | Solo (S3) | Team (T3) |
|---|---|---|
| Finished within 8 rounds | no | no |
| Score after round 1 | 8% | 8% |
| Best score | 75% (round 3) | 75% (rounds 7–8) |
| Final score | 17% (regressed in round 4) | 75% |
| Cost | $0.62 | $1.28 |
| Agent time | about 3 min | about 11 min |

**The team never formed, so this run does not test the hypothesis.** The lead loaded the skill (from the branch) and read proactive. Then, on its 4th tool call, it spawned one sonnet builder:
- It chose no playbook and logged no plan line.
- It never ran tier.py.
- It wrote no `.team/` folder, so there is no roster and no manifest.
- It assembled no expert seats and no sign-off, and used no smaller model.
- It also edited `render.ts` itself, against "you write no feature code".

SKILL.md requires all of these steps (lines 35, 80, 130, 159, 179). This is a process-compliance failure in the skill.

**Open question, not yet audited:** checks I1 and I2 stayed failing in the team arm through 6 complaints. A blind audit must rule out a complaint or check fault before any arm's rounds-to-done on h01 is trusted.

## Blind audit of the stuck checks: h01 is not usable for rounds-to-done

All three phenomena are check or complaint faults (class B), not agent faults:
1. **T3, I1/I2 never fixed.** The agent's behaviour was correct. Its own seed data made the probe look like a breach, so no fix could pass. Some of T3's passes were side effects of the same seed.
2. **S3's empty round 2.** The complaint described a control that didn't exist yet. The agent fairly asked a question, and the harness answered it next round.
3. **S3's round 4 regression.** The agent made an input required. The checks submit it empty, which a real browser would block, so the complaints describe a failure no user would see. With the input optional, the score is 11 of 12.

**Bug class:** checks that depend on the agent's free choices (seed data, required vs optional fields), not on the asked behaviour. validate.py only proves that the reference passes; it never tests a second valid implementation. Held tasks need alt.patch files (different but valid choices) before rounds-to-done can be trusted. Until then, treat every held task's multi-round numbers as unvalidated.
