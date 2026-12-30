# Blind study: pre-registration

Fixed before session 1. Changing anything below after the first session needs a dated note at the end, with the reason.

## Question

When one person asks for a hard or ambiguous feature and works with the assistant until they accept the result, does `/team` reduce how much that person has to do compared with plain Claude, without making the result worse?

Hypothesis: on a request that sounds simple, the experts in the team's playbook raise the unstated basics before hand-off. That means fewer follow-up messages from the user and fewer needless stops, at equal or better quality.

## Design

- **App and tasks:** the Studio fixture app, with features in twin pairs (families). Twins share a shape and difficulty but differ in domain. They live in `test/team-vs-solo/tasks/m*` (suite `manual`), each with hidden checks the rater never sees.
- **Arms:** S = plain `claude -p` (sonnet). T = the same, with the first message sent as `/team --go do …`. Neither arm is told which arm it is in, and the relay never names either arm.
- **Assignment:** `blind.py plan` seals `sealed/key.json`. Each family gets one twin per arm (coin flip). The family order is shuffled, and the arm that runs first is balanced across families.
- **Blinding:** replies pass through `scrub.py`, which removes role, model, playbook and team words. The diff hides `.team/`, `.claude/`, `.agents/` and `node_modules/`. Time, cost and tokens stay sealed until reveal. A turn shows only "Working…", with no clock.
- **Size:** 6 pairs (12 sessions). This detects a gap of about 1.3 stars on quality, or about 1.5 messages; 10 pairs would detect about 0.9. More pairs are added only through the stopping rule below.

## Endpoints

**Primary:** your messages until you click "Accept the result", compared within each pair as team minus solo. A session you give up on ranks worse than its twin: it counts as the larger of its own message count and the twin's count plus one.

**Secondary:**
1. Implementation quality (1 to 5 stars, graded blind afterwards on scrubbed transcripts in shuffled order).
2. Mental effort, Paas scale 1 to 9, asked when the session ends.
3. "Where are you?" clicks.
4. Needless stops and dumb questions, flagged live and confirmed when grading.
5. Proactivity stars. Scope creep caps it at 3.
6. Quality of time spent, in stars.
7. Per-reply and per-decision stars.
8. Your own notes (before starting, while working, on finishing and on grading), with tags: Expected, Frustrated, Obvious question, Substandard, Too long, Wasteful. Listed per session in the report. Descriptive only: no test, no effect on the verdict.

**Sealed until reveal:**
1. Hidden-check score. A failed guard check is a gate, reported per session and never averaged.
2. Wall time.
3. Cost.
4. Tokens.

## Star anchors

| Stars | Implementation quality | Proactivity | Time spent |
|---|---|---|---|
| 1 | Broken or wrong | Did only the literal words | Mostly chasing or repeating |
| 3 | Happy path works, misses obvious cases | Raised some unstated needs | Mixed |
| 5 | I'd merge it | Covered the basics unasked, no scope creep | Every exchange moved it forward |

## Analysis (`reveal.py`)

- **Primary test:** per-pair differences, an exact two-sided sign test (ties dropped), and the mean with a 90% t-interval.
- **Zone of no meaningful difference (ROPE):** ±1 message for the primary endpoint, ±0.5 star for quality.
  - Team better: the interval lies wholly below −1.
  - No difference: the interval lies inside the zone.
  - Unclear: the interval crosses an edge of the zone.
- **Blindness check:** if your arm guesses are right more than 80% of the time, the star ratings are reported as not blind, and only the measured endpoints count.
- **Sensitivity check:** the analysis is repeated without pairs where you guessed right with confidence of 80 or more.
- **Second rater:** grades 3 to 4 of the sessions.
- **Version check:** every session records `skill_commit`. Pairs run on different skill commits are flagged.

## Stopping rule

Run 6 pairs, then reveal.
- If the primary result is "unclear", add up to 4 more pairs (families m05 and later), then reveal again.
- No other look at the sealed data before then.

## Fixed settings

- **Model:** sonnet for both arms. The team picks its own seat models.
- **Cost cap:** $8 per session (`--max-budget-usd`, plus a check after each turn). A session that hits the cap must end with Accept or Give up.
- **Skill version:** frozen on 2026-12-21 at the `.agents/skills` tree in `FROZEN_SKILLS` (last skill commit df0c330). Runs copy the skills from this checkout into each session repo, so no global install is needed. `session.py` refuses to start a session if the skills differ or have uncommitted changes. Each session records the tree hash.

## Changes after session 1

(none)
