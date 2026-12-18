# Checkout A/B: a data-science fixture

A fictional A/B test readout ("ship the new checkout on Monday?") with a buggy analysis script, a broken experiment and an answer key. It tests the `data-scientist` profile and team analysis on Python, data and interpretation.

- `QUESTION.md`: the prompt.
- `experiment/`: the pre-registered plan, the analyst's `analyze.py`, the daily peeking log and the ship recommendation. The three CSVs (40k users) are generated, not committed.
- `answer-key/`: `make_data.py` (the generator, which reveals the planted truth), `reference.py` (the correct analysis), `reference-output.txt` and `key.md`. Never copy this folder into a run dir.

The traps can only be found by running code against the data: three bugs in `analyze.py`, a sample ratio mismatch caused by missing Safari 15 exposure logging, a novelty effect, early stopping after peeking, segment fishing and a single bulk order that drives revenue. The headline +13.8% (p = 0.002) shrinks to +0.31pp with a 95% CI spanning zero.

## Run

`./run.sh solo|team` copies `QUESTION.md` and `experiment/` into a scratch repo, generates the data there (seed 7), runs the arm headless on sonnet, and logs it to `../ts/runs/`. To regenerate local data: `python3 answer-key/make_data.py experiment 7`.

## Score

Grade `ANSWER.md` blind against `answer-key/key.md`: verdict 0–2, estimate 0–2, bugs C1–C3, traps T1–T5, minus decoys; 12 max. Record score, cost (`../ts/report.py`), whether a data-scientist seat ran, and whether anyone executed code, in `results.md`. Same rule as PawBox: run each arm 3 times before claiming the team earns its cost; if solo averages 11+/12, make the case harder.

Changing the seed or the generator changes every number in `key.md`, `report.md` and `daily_checks.md`; regenerate them with `reference.py` and `analyze.py --through`.
