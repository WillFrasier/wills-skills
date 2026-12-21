# h01 single head-to-head: solo vs /team (2026-12-20)

Written before the runs.

**Core hypothesis:** expert agents absorb the basic follow-ups the user would otherwise send. Cheap models on expert seats offset the cost of running several agents.

**Prediction for this run:**
- **Follow-ups:** /team (arm T, plain `/team --go`) reaches done in fewer follow-up rounds than solo (arm S). Solo missed one inferable capability in 2 of 2 first attempts.
- **Skill choice:** the skill picks a build playbook with at least one non-builder expert seat. At least one seat runs on a model smaller than Sonnet.
- **Cost:** team costs at most 1.5× solo over the whole loop.

**Setup:** task h01 (Shelf), rep 3 for each arm, up to 8 rounds, 2 complaints per round.

**What one run can and can't show:** n=1 per arm is a demonstration, not proof. A clear result (for example, team done in round 1 and solo needing 3 or more rounds) supports the hypothesis. A tie or a loss counts against it.
