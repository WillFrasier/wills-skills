# Live user: a simulated person asks for a feature

A person who isn't technical asks for a change to a tiny app, in their own words, and talks with the assistant until they accept it or give up. Nothing after the first message is scripted. The run measures how much chasing they had to do and how good the result really was, for plain Claude (`S`) and `/team` (`T`).

```sh
npm ci                                                           # once: the pinned browser tool (needs Google Chrome)
python3 live.py run --scenario limits --persona kim --arm S,T    # prints the plan and the most it can cost
python3 live.py run --scenario limits --persona kim --arm S,T --yes
python3 live.py rejudge <run folder name> --yes                    # after changing a rubric, score saved work again
open runs/report.html
```

`--scenario`, `--persona` and `--arm` take comma lists and run every combination; `--n 3` repeats each one.

## Who does what

| Party | Sees | Never sees |
|---|---|---|
| Assistant | the app's code, a browser, the person's messages | the person's expectations, the rubric |
| Person (`user.md`, `personas/`, `scenarios/`) | the replies and the running page, on a laptop and at phone size | code, files, a shell |
| Judge (`judge.md`) | the finished app, its diff, the person's messages, the replies with team wording removed, and a count of the assistant's browser use | which side it is (as far as the filter manages) |

- The first message is fixed per scenario and person, so both sides get the same words.
- The person expects tests, a security check, corner cases and a visual check without having to ask. They also have a private list of things to try on the page (`try` in the scenario), and can't accept until they've tried them all. They never say so up front. If the replies don't cover one, they ask, and that message counts as chasing.
- The person takes the assistant's word for what they can't check. The judge then checks those claims.
- The same complaint three turns running ends the run as given up.

## What it measures

Messages sent, messages spent on chasing and for what, how many things were broken at the first try, poor questions (obvious or jargon), effort, stars, judge score, false claims, and the assistant's time and cost. Simulating the user and judging are costed separately.

Results so far, and known faults: [`results.md`](results.md).

## Limits

- The person is a model, so treat differences between two single runs as noise. Repeat with `--n`.
- Chasing counts what the assistant *said* it did. Read it next to the judge score and false claims: an assistant that claims everything gets chased less.
- The judge is a model too. Read its evidence before trusting a surprising verdict.

## Adding a scenario or person

Scenarios so far: `limits` (easy), `take-off` (medium), `wizard` (hard: a multi-step form with different rules at each step), `organiser` (hardest: waiting lists, private links, a private page and a lock). Two are left open on purpose, to reach the bigger playbooks: `mess` (a vague request; the person has expectations they only mention when they notice one missing) and `vanish` (sign-ups went missing; `variants/vanish` plants two separate causes).

Before paying for a team run, `live.py route --scenario mess,vanish --yes` shows the playbook the skill picks.

Add `scenarios/<name>.json` with an opening for each person, or `personas/<name>.md` plus an opening in each scenario. Openings must not mention tests, security, phones or corner cases; `tests/test_live.py` checks that. The potluck app ships with flaws on purpose: a dish name can run as code, blank sign-ups are accepted, and the form overflows on a phone.

Free end-to-end test: `python3 -W ignore tests/test_live.py`.
