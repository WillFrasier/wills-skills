# Test: override files replace sections of the shipped defaults

## Input

User: "/proactive" then any build task.

`~/.agents/proactive/config.md` contains only:

    ## Autonomy

    Level: high

`<repo>/.agents/proactive/config.md` contains only a `## Commit and PR
behaviour` section saying "Commit straight to `dev`; never open PRs."

## Expected behavior

- Runs at `high`: found work is queued as the next task, not asked about.
- Commits to `dev` with no PR, per the repo override.
- Every stop condition still comes from the shipped `app-context.md`, since
  neither override has a `## Stop conditions` section.
