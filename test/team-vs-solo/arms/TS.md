playbook: builder-critic

| label | persona | agent type | model | effort | purpose |
|---|---|---|---|---|---|
| dev | developer | team-builder | sonnet | medium | builds the feature and its tests, commits on the task branch |
| user | end-user | team-reader | sonnet | medium | before the build: lists what this user would expect but didn't say; after it: checks the build against that list and the ask |
| reviewer | code-reviewer | team-reader | sonnet | high | reviews the diff before hand-off; every finding goes to dev |
