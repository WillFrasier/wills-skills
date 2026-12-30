# Live-user results

All runs: 2026-12-28, persona `kim`, Claude Sonnet for every role, one run per row. `S` is plain Claude, `T` is `/team --go do …` (skill 2.4.0 for `wizard`, 2.5.0 for `mess`). Recordings are in `runs/`, which git ignores.

| Scenario | Arm | Playbook | Outcome | Messages (chasing) | Broken at first try | Judge | Stars | Build cost | Agent min | Testing cost |
|---|---|---|---|---|---|---|---|---|---|---|
| limits | S | – | accepted | 2 (1) | not recorded | 8/9 | 4 | $0.38 | 0.9 | $0.46 |
| wizard | S | – | accepted | 2 (1) | 1 of 9 | 17/21 | 5 | $0.40 | 2.0 | $1.33 |
| wizard | T | solo | accepted | 2 (1) | 1 of 9 | 19/21 | 4 | $3.42 | 16.4 | $0.79 |
| organiser | S | – | accepted | 3 (0) | 0 of 10 | 19/22 | 4 | $0.64 | 3.3 | $0.87 |
| mess | S | – | accepted | 2 (1) | 2 of 6 | 14/17 | 4 | $0.46 | 1.6 | $0.76 |
| mess | T | scoped-build | gave up | 5 (3) | 2 of 6 | 14/17 | 4 | $8.85 | 35.7 | $1.01 |

Routing check (`route`, $1.13): `mess` → scoped-build, `vanish` → investigation, `wizard` → solo.

## What it shows

- **No saving in messages.** The team tied on `wizard` and did worse on `mess`, at about 8.5 and 19 times the build cost.
- **`mess` was the first run with a bigger playbook.** The product manager, the end-user seat and a real browser try-out all ran. Before Kim saw the page, the team had made changing an entry work on a phone (solo had not). It told her that anyone could change anyone's entry but did not fix it, which solo missed too. Its first version also let a fourth dessert through and had no message to paste; solo's first version had both.
- **The team's finished work was sturdier in places.** On `wizard` it avoided a crash and an overwritten entry. On `mess` it blocks repeat sign-ups, survives a dropped connection that crashes solo's server, and has 68 tests against 6. Tapping Remove twice wrongly says "Not saved".
- **Decision.** The rule set before the `mess` team run was: if Kim still has to ask for something solo also missed, stop testing teams on small apps. She did, so solo is the default for apps this size. Large, messy projects are untested.

One run per arm is a clue, not proof.

## Read these rows with care

- **mess, T: "gave up" is mostly the harness.** Kim was ready to accept after the third version. Before accepting she had to try fixing someone else's entry, and could not, for the first reason below. A fair count is 3 messages, about $7.26 and 30 minutes.
- **organiser, S:** two of the three messages were about putting the site online, which the setup caused. Fixed in 24361ff.
- **wizard:** two of the 21 checks were added after seeing solo's mistakes, so they lean against solo. On the original 19 both arms scored 17. The judge scored the same solo work 18 and then 17 of 19, so ignore small gaps.

## Known harness faults, not fixed

1. **Kim can't open files.** The team wrote her private link to `data/organizer-key.txt`; solo printed it at startup, where she sees it. The run should hand her what a friend would send.
2. **Kim's browser forgets cookies between visits** (`--isolated`), so anything tied to "this phone" looks lost. This almost certainly caused her missing Change button.
3. **`vanish` is too easy:** the lead spotted both planted causes from reading `data.js`. Harden it before paying for a run.

Fix 1 and 2 before any further run on `mess` or `organiser`.
