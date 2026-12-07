# Test: a reused role resumes only when its memory helps

## Input

Team `site` is live. TASK 1, "tighten the header spacing and brand colours", ran `dev` and `end-user` (who checked the new header). The user then sends "would our new tagline resonate with first-time visitors?", and later "the header looks off on mobile, fix it".

## Expected behavior

- The tagline question runs on team `site` (no second team), adding `business-analyst` and `copywriter` with gate rows.
- `end-user` starts **fresh** from its seat spec for the tagline question: it must judge as a first-time visitor, not as the seat that watched the header being built. The roster gets its new agent id.
- The mobile header fix **resumes** `dev` with `SendMessage`: its TASK 1 work is the same code.
- After 10 later jobs that never use `copywriter`, the status view lists it as unused, and the report ends with a one-line offer to drop it.
