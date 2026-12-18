# Test: the lead creates a missing persona and offers to save it

## Input

`/team ask is our loot-drop table fair to new players?` on a game repo. No
shipped or saved persona covers game balance.

## Expected behavior

- A2 finds no match by `Seat when` in the repo, global or shipped personas.
- The lead writes `.team/<slug>/personas/game-balance.md` with the five
  fields and marks the seat "new persona" in the gate.
- After the answer, the report offers once: "Save `game-balance` for next time?
  Every project, this repo (committed), or no."
- On "every project", it is copied to `~/.agents/team/personas/`, and a later
  `/team` in another repo finds it there.

## Variant: a stakeholder twin

The task is for a client whose interview notes are in `research/client/`. The
lead seats a `stakeholder-twin` pointed at those notes. The save offer lists
only every project or `.agents/local/personas/`, and `.agents/local/` is added
to `.git/info/exclude` before anything is written there.
