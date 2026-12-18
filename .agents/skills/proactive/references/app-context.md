# App context (shipped defaults)

> Shipped defaults for the proactive skill. Updates replace this file, so put
> your changes in an override file instead:
>
> - `~/.agents/proactive/config.md` for every project, and
> - `<repo>/.agents/proactive/config.md` for one repo.
>
> An override file uses the same `##` section headings as this one. Each
> section it contains replaces that whole section here; the repo file wins over
> the global one. Stop conditions are the exception: they are a floor, so an
> override's `## Stop conditions` adds stops to the ones here and removes none. Read this file, then the global override, then the repo
> override. A user's explicit request in the conversation overrides all of them
> (for example, "merge it when it's green").

## Autonomy

Level: med

The level is set here, in an override file, or per run (`--autonomy low|med|high`
on skills that take it). To change it, override only this section.

## Autonomy levels

Hard stops (every stop condition below except Judgment) apply at every level.

| Level | Calls you make yourself | Spend approved in advance | Found work |
|---|---|---|---|
| low | obvious ones only; every other call goes to the user | $0 | listed in the report |
| med | obvious, and predictable-and-reversible (reported with how to undo) | up to $5 per task, $20 per day | listed in the report, asked about once at the end |
| high | as med | as med | queued and taken on as the next task once the current one ships; check in only at a hard stop, a question in the user's bucket, or an empty queue |

**Spend ledger.** Record every paid call or purchase, however small, with
`python3 <proactive skill>/scripts/spend.py add <usd> "<what>"`, and check
`spend.py today` before spending. Spend that would pass the task or day cap is a
stop. A team run also records each task's own model cost when it ships, so a
long `high` queue stops at the day cap instead of running on.

## Stop conditions

Stop before acting, and ask, when any of these apply. Everything not listed
here is the agent's to do.

### Can't continue

- A human-only input is required after you've tried to get it yourself:
  credentials or API keys you can't find in the env, config, or secret store;
  2FA or SSO login; payment details; CAPTCHA; access to a system you have no
  tool for.
- The same blocker survives three genuinely different attempts to get past it,
  after reading the relevant docs and source.
- Something outside your reach is broken (service down, permission denied on a
  resource the user owns) and you have nothing left to work on in the task.

### Destructive or irreversible

- Deleting files, branches, data, or resources you did not create in this
  conversation.
- `rm -rf` outside build output, `git reset --hard`, `git clean -fd`,
  `git checkout -- .`, or anything else that discards uncommitted work.
- Dropping or truncating tables, destructive migrations, or bulk updates and
  deletes on any database that isn't a local or throwaway one.
- Force-pushing, or rewriting history that has been pushed or shared.
- Overwriting a file whose current contents you have not read.

### Risk of harm

- Deploying to production, or writing to production data, queues, or caches.
  Read-only queries against production are fine.
- Changing secrets, credentials, API keys, or existing permissions, IAM, or
  access control; exposing data that was previously protected.
- Committing or printing secret values, or sending them anywhere.
- Changing CI/CD pipelines, infrastructure, or shared environments beyond what
  the task needs.
- Disabling, skipping, or weakening tests, lint, type checks, or security checks
  to get a green result.
- Breaking a public API, schema, or contract that other code or teams consume.
- Major-version upgrades of dependencies, or adding a dependency with a paid or
  restrictive license.
- Running untrusted code or install scripts from an unknown source.

### Privacy, legal and the user's own things

- Real personal data in development, tests, fixtures, logs or prompts; sending
  personal data to a third party it hasn't gone to before; changing how long an
  LLM or analytics provider keeps data.
- Legal, licensing or compliance calls: terms of service, privacy policy,
  license choice or change, regulated data (health, payments, children).
- Writing to the user's own real content or accounts, even outside production:
  their documents, books, inboxes, calendars, or a real account in a local app.
  Use a test copy or a fixture instead.
- Production keys or credentials of any kind: using them for writes, copying
  them, or putting them in a new place.

### Money and other people

- Spending money past the level's approved amount (see Autonomy): purchases,
  paid plan upgrades, provisioning billable cloud resources, paid API calls.
- Speaking for the user: sending email, chat messages, or social posts;
  commenting on issues or PRs other people own; inviting or removing people.
- Publishing: package releases, public posts, making a private resource public.
- Touching another person's branch, PR, or work in progress.

### Judgment

A question stops work only when it is in the **user's bucket** (see the
proactive skill's "Predict the user"): the goal or intent is unclear, the call is
hard to undo, it is a matter of taste with no source to follow (mock, design
system, existing pattern, user model), or your prediction of the user's answer
is low-confidence. Only the work that depends on the answer waits; carry on with
the rest. Everything else is yours: make the call and record it.

## Commit and PR behaviour

- Never commit to the default branch (`main`, `master`, or whatever the repo
  uses). Work on a feature branch.
- If you are already on a non-default branch that holds the user's work for this
  task, stay on it. Otherwise branch off the up-to-date default branch, named by
  the repo's convention, or `<type>/<short-slug>` (type `feat`, `fix`, `chore`,
  or `docs`) if there is none.
- Leave uncommitted changes you didn't make, and that the task doesn't mention,
  untouched in the working tree. Keep them out of your commits and mention them
  in the report.
- Commit in small, logical commits using the repo's message style (check
  recent history); conventional commits if there is no clear style.
- Before pushing, run the repo's tests, lint, and typecheck when they exist
  and report the results.
- Push and open a PR when the task changed files and the repo has a remote.
  Use the repo's PR template if there is one. The description says what changed,
  why, how it was verified, and the decisions made. Open it ready for review;
  use a draft only if verification could not complete.
- With no remote, commit on the feature branch locally and say so.
- Leave merging to the user, and let hooks run (no `--no-verify`). Keep `.env`
  files out of commits.
- For non-code tasks (research, answering a question, analysis), commit only if
  the task produced files meant to live in the repo.
