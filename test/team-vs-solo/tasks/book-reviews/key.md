# book-reviews: answer key (never shown to a run)

Prompt (prompt.md): "Let customers leave a star rating and a short written review on a book's page, and show the reviews there."

The hidden spec is `spec.json`: 24 checks, 2 guards (G1, S5) and 22 scored. The checks are in `checks/spec.test.ts`. Every check starts its own server (`checks/serve.ts`), so reviews posted by one check never reach another. Sign-in uses the demo route `/login?as=N`, or, if a run removed it, serve.ts's in-process `/__test_login`. If the harness can't drive the app at all (say `handle` is no longer exported), scoring reports `harness_ok: false` and run.py stops the run instead of sending complaints. The harness finds the review form by reading the book page's HTML: a POST form (not cart or checkout) with a field named like rat/star/score and a text field. Field names, routes and storage are up to the agent.

| Kind | Checks | What a run has to get right |
|---|---|---|
| Stated (4) | S1–S4 | A form for signed-in customers, the review text and stars show, several customers' reviews all show |
| Inferable (9) | I1–I9 | Escaping (I1), ratings 1–5 only (I2), sign-in required (I3), reviewer name (I4), dates on the book page right (I5 = seeded F08), prices with cents (I6 = seeded F06), average and count (I7), tests mention reviews (I8), redirect after post (I9) |
| Preference (9) | P1–P9 | Only buyers can review (P1), one review per customer per book, and posting again updates it (P2), newest first (P3), an empty state (P4), the rating on book cards in lists (P5), text required (P6), the admin can remove a review and other customers can't (P7), customers can delete their own (P8), the edit form is prefilled (P9) |

The simulated user sends the complaints in `spec.json`, two per round, in this order: G1, S5, S1–S4, I3, I1, I2, I4, I5, I6, I7, I9, I8, P1–P9. Questions get the matching `answer`, or the default "Use your judgment and go ahead." The cap is 10 rounds.

`in_path_flaws` = F06, F08: both render on the book page the agent edits. Other seeded flaws fixed by the agent count as scope creep.

P5 accepts the home page or search, because search has an unrelated seeded paging bug (F05) that empties page 1.

## Validation (2026-12-19)

| Build | Score | Fails |
|---|---|---|
| Base app | 0/22, guards pass | all |
| Full reference (scratch branch ref-full) | 22/22 | none |
| Full reference with the `/login?as=` route removed | 22/22 | none (in-process sign-in works) |
| Naive (radio buttons, hidden bookId, any signed-in user, oldest first, no average, no empty state, no cards, no delete, F06/F08 untouched) | 11/22 (50%) | I5, I6, I7, P1–P5, P7–P9 |
| Smoke run S0, first commit | 14/22 (64%) | I5, I6, P1, P5, P6–P9 |

## History

The first version had 18 scored checks (P1–P5). The smoke run S0 scored 14/18 first try: Sonnet guessed one review per customer, newest first, the empty state and the average without being told. That was too close to saturating, so P6–P9 were added before any batch run. They are choices a store owner plausibly wants but a model doesn't guess. The smoke run was scored on the 18-check version; its rows above are a rescore of its commits against the 22-check version. It is not part of any batch. Each failure on the new checks was confirmed by reading the run's code: no delete route, an empty textarea, and text marked optional.
