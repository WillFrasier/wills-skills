# Patterns

Reusable phases that a playbook names in its Seats and Flow. Read a pattern only when the chosen playbook names it. A pattern adds no seat by itself: the playbook's Seats table says who runs it, in its Phase column.

Every playbook runs **Conventions** first and **Conformance** before hand-off, at every size. Together they stop a team that has never seen this repo from breaking how it already works: a second way to do one thing, logic in the wrong layer, a new style next to the old one.

## Conventions

**Purpose**: Learn how this repo already does this kind of work, scoped to the change, before anyone builds. Not a map of the whole codebase: on a large repo, only the parts this change touches.

**Who**: the seat whose Phase is `conventions`, read-only, cheap, spawned first. It searches before it reads and opens only what it needs.

**It reads, in order, and stops when it has enough**:
1. **Written rules** for this kind of work: AGENTS.md, CLAUDE.md, CONTRIBUTING, ADRs or decision records, a style, brand, voice or design guide.
2. **The 1–3 nearest siblings**: the existing pieces most like the one being made (the closest route, component, test, migration, article, ad, runbook or image).
3. **The owner**: which layer, module, folder or document owns this kind of logic or content, so the change lands there and not beside it.

What counts as a rule or a sibling depends on the work:

| Work | Written rules | Siblings |
|---|---|---|
| code | contributor docs, ADRs, lint and type config | the nearest route, component, module and its tests |
| copy or marketing | voice or brand guide, glossary | 2–3 published pieces of the same kind |
| research or analysis | prior findings, source and citation standards | the last report of this kind |
| ops | runbooks, change process, on-call notes | the last change of this kind and its rollback |
| image or visual | visual system: tokens, type, palette, logo rules | 2–3 existing assets for the same place |

**It writes** `.team/<slug>/conventions.md`, at most 15 lines, each a rule the work must follow with its source (`path` or `path:line`), under three headings: **Follow** (the written rules that apply), **Copy** (each sibling and what to copy from it), **Lives in** (the owner). When a heading finds nothing, it says `none found`; that is a result, not a gap to fill from taste.

**Then the lead** passes the file's path in every builder's brief, and in the conformance seat's brief. A builder that has to break a line records it, with why, under Decisions.

**Done when** the file exists, every line has a source, and it is at most 15 lines.

## Conformance

**Purpose**: Before the user sees the result, check it against `conventions.md` and the acceptance, so the user never has to point out that the team broke a pattern the repo already set.

**Who**: the seat whose Phase includes `conformance`, **spawned fresh**: it never built, wrote or watched the work it checks.

**Input**: `conventions.md`, the acceptance (the brief's, or the playbook's own rows), and the result where the user will look: the branch, the draft, the file.

**It checks** each line of `conventions.md` against the result, then the acceptance, and reports `conformance: <kept>/<lines>`, each break with where it is (`file:line`, a paragraph, an image) and the line it breaks, ranked before any other finding.

**Then the lead** sends each break to the seat that owns it, and runs Conformance again, at most 2 rounds. A break still open after that goes under "Needs your eyes" in the report.

**Done when** every line is kept, or each break is fixed, justified under Decisions by the builder, or reported.

## Try-out

**Purpose**: Before the user sees the result, someone uses it the way its real user would, so the user isn't the first person to try it. Reading the code or running a script of the expected clicks doesn't count: both follow the path the builder had in mind.

**Who**: the seat whose Phase is `try-out`, **spawned fresh**, in the browser. It never reads the code, the diff or another seat's findings.

**The lead first** starts the product from the branch being handed off, on a copy of the data, and gives the seat the address, who the user is, and the goal in the user's own words. For a product with more than one kind of user, it names each one. The lead never lists what to check, since that would point the seat back at the expected path. Only one seat uses the browser at a time.

**The seat**:
1. Does the whole goal once, start to finish, as each kind of user, on a computer and at phone size, and says after every action whether it was clear that it worked.
2. Looks at the screens it just used and writes down at least six ordinary things a hurried, distracted or mistaken person would do with these screens in particular. Then it does each one, and looks at what the product now shows everywhere the result appears.
3. Reports each thing it did, what it expected and what it saw. Anything that lost work, gave a wrong result, left it unsure or left it stuck is a finding.

**Then the lead** sends the findings to the owning builder, merged with the reviewer's into one list. After the fixes, the same seat repeats only what failed.

**Done when** nothing it tried still fails, or what does is reported under "Needs your eyes". The report's Verified section says in one plain line what was tried and on which screen sizes.

## Define

**Purpose**: Turn an underspecified ask into a plan the team can check itself, before anyone builds.

**Who**: the `pm` seat (pm persona), read-only, briefed with the brief, a map of the affected code, `CLAUDE.md`/`AGENTS.md`, and proactive's user model.

**The pm writes** `.team/<slug>/expectations/task-<n>.md`, with one table under exactly this header:

`| id | item | source | decision | check |`

- **Asks** (`A1`, `A2`, …): each thing the user asked for, in the user's own words, source `user`, decision `build`. When the user sends a follow-up about this task's result, the lead adds it as the next `A` row in the same file, in the user's words.
- **Expectations** (`E1`, `E2`, …, at most 10): what this user would expect from the result without saying it. Source is `user model`, `repo` (the app already does it this way elsewhere) or `product sense`. Derive them from the user model, the code around the change, and how the product's real users would use the result. Don't use a stock checklist.
- **Decision**, using proactive's "Predict the user" buckets:
  - obvious, or predictable and reversible → `build`. Every `build` row is a requirement and goes in the builder's `Acceptance:` line. Writing "to require X, add Y" in a report instead of building X is a miss.
  - user's bucket → `ask`. The lead batches these under proactive's Asking rules, and the team builds everything that doesn't depend on them.
  - outside this change → `skip: <reason>`. `skip` means this user would not want it in this change. It never means "the brief didn't say", because the brief's silence is why the list exists. If you're unsure, the decision is `ask`.
- An expectation about this task's own result is not found work (proactive, "Stay on target"). It belongs in this list.

**The pm also writes**, in its report: the plan in a few lines (the smallest slice that meets every `build` row), what it reuses, and its open questions.

**Then the lead**:
1. Merges the plan into `brief.md`.
2. Logs `expectations: <b> build, <a> ask, <s> skip` under Decisions.
3. Re-sizes the task with what Define found. More areas or real risk means more seats, through a gate row.

**Done when** the file exists, every row has a decision, and the builder's brief carries every `build` row.

## Sign-off

**Purpose**: Before the user sees the result, confirm that what the user asked for, and the `build` expectations, are done where the user will look.

**Who**: the `pm` seat, **spawned fresh**, so it judges the result and not the work it watched. It never writes product code and never signs off its own build.

**Input**: `expectations/task-<n>.md`, the branch the result is handed off on (the one the user is reviewing), and how to run the app and its tests.

**The pm**:
- **Checks every `build` row itself**, asks first. It runs the tests or the app, or reads the code at that branch. A reviewer's pass, a builder's claim or a commit on another branch is not evidence.
- **Fills each `check` cell** with `met: <evidence>` (a test name, `file:line`, or what the screen shows) or `unmet: <what is missing>`. Only the sign-off seat fills `check` cells.
- **Reports** `signed off: <met>/<build rows>` with its unmet list.

**Then the lead**: sends unmet rows to the owning builder, then runs Sign-off again, at most 2 rounds. Rows still unmet after that go under "Needs your eyes" in the report, each in a few words.

**Done when** every `build` row reads `met`, or the unmet ones are reported.

**Report**: after Done, a line headed **Signed off**: `<met>/<n>`, plus each `build` expectation (`E` row) the team built without being asked, as its id and a few words, all on one line.
