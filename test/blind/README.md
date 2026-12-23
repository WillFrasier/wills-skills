# Blind study: solo vs `/team`, graded by you

You ask for a feature in a chat page and keep going until you accept the result or give up. You never learn which arm you got until the end. The design and analysis are fixed in [PREREG.md](PREREG.md).

## Run it

```sh
cd test/blind
python3 blind.py plan --pairs m01:m02,m03:m04 --cap 8   # seals the order; don't open ~/blind-study/sealed/
python3 blind.py serve                                 # open http://127.0.0.1:8765
```

In the browser:

- **Chat** until you would merge the result. Click **Needless stop** or **Dumb question** under any reply that earns it. Click **Where are you?** whenever you would have asked for a status.
- **Notes** (never sent to the assistant): type in the dashed box above the chat at any time, including before your first message and while it works. Add a tag if one fits. A reply's **Note** button ties the note to that reply.
- **Accept the result** or **Give up**. Then make your guess (solo or team), say how sure you are, and rate your mental effort.
- When every session is done, open **/grade** and star each session. They appear in shuffled order.
- Then reveal the results:
  ```sh
  python3 blind.py reveal
  ```
  This writes `~/blind-study/report.md`.

`python3 blind.py status` shows progress without showing arms. `plan --add m05:m06` adds families later. If the server stops mid-turn, restart `serve`: it marks that turn as interrupted.

## Files

| File | Job |
|---|---|
| `blind.py` | plan, local server, status, reveal |
| `session.py` | one session: setup, relay turns to `claude -p`, diff, finish (hidden checks, tokens, bundle) |
| `scrub.py` | removes arm tells from replies (`python3 scrub.py --audit` checks stored runs) |
| `decisions.py` | turns the final diff into 3 to 7 neutral decisions to grade |
| `reveal.py` | joins key and grades, and writes the report |
| `pages/` | chat page and grading page |
| `stub_claude.py`, `tests/` | free end-to-end test: `python3 tests/test_blind.py` |

Study data lives in `~/blind-study` (set `BLIND_STUDY` to move it), outside the repo, because it holds your own messages.
