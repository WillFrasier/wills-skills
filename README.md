# wills-skills

A collection of agent skills.

## Skills

| Skill | Description |
|-------|-------------|
| [`copy-writer`](.agents/skills/copy-writer/SKILL.md) | Expert web copywriting for any UI text: headlines, subheads, body, CTAs, button labels, onboarding, empty states, errors, tooltips, and microcopy. Use when writing, rewriting, tightening, or critiquing copy for a web page or app screen, or when the user says the copy "isn't professional," "sounds off," or "needs a copywriter." Always establishes the copy's role, page context, audience, and goal before writing, and asks the user when any of those are unknown. |
| [`ad-research`](.agents/skills/ad-research/SKILL.md) | Research target communities (e.g. Reddit) and the product's own data sources for ad inputs. Outputs research-brief.json for the ad-copy skill. Use when you need audience intelligence, pain points, community language, or real product proof for ads. |
| [`ad-copy`](.agents/skills/ad-copy/SKILL.md) | Write high-converting Reddit ad copy with 3-round iteration. Reads research-brief.json (from ad-research), outputs README.md. Use when you have an ad concept and need audience-specific copy that sounds authentic to the target community and leads with real product proof. |
| [`ad-design`](.agents/skills/ad-design/SKILL.md) | Create unique Canva designs for Reddit ads. Reads the ad's README.md (from the ad-copy skill), generates original visual concepts via Canva MCP. Use when you have ad copy and need a 1080x1080 Reddit ad image. |
| [`ad-render`](.agents/skills/ad-render/SKILL.md) | Turn approved ad copy plus supplied images into a finished ad image at exact platform dimensions. Generates the design via Canva, exports to PNG, and refuses to ship anything that fails a visual QA gate. Use whenever the user asks to render, produce, redo, resize, or fix an ad visual, ad creative, ad image, or a set of size variants, or points at an ad folder containing ad.json. Also use when an existing ad visual is described as generic, off-brand, cropped, illegible, or "not production ready". This skill does visual production only; it does not write, rewrite, or strategise copy. |
| [`senior-pr-reviewer`](.agents/skills/senior-pr-reviewer/SKILL.md) | Senior engineer PR reviewer. Be direct and blunt — flag problems only, no praise. Use proactively after writing or modifying code, before opening a PR, or when the user asks to review a branch, diff, or PR ("review this PR", "code review", "review my changes", "review the diff"). Covers logic correctness, security, structure, code smells, NIH/reinventing the wheel, stack-specific patterns, type safety, and test coverage. |
| [`bert`](.agents/skills/bert/SKILL.md) | bert takes one task end-to-end — understand, spec, code, review, test, then ship a feature branch and open a PR. Use when the user says "bert", gives bert a task, or asks for a change to be implemented and delivered start-to-finish as a pull request. |
| [`got-tests`](.agents/skills/got-tests/SKILL.md) | Review a pull request or branch diff and decide whether the changed code has enough unit tests to catch real bugs, then name the specific missing tests, each tied to a plausible bug it would catch. Language and framework agnostic. Use whenever the user asks if a PR has enough tests, wants a test gap or test quality review, asks "what could break", "are we missing tests", "is this safe to merge", or points at a diff, branch, or PR and cares about test protection, even if they never say "unit tests". Also use when reviewing a PR that changes behavior but touches few or no tests. |
| [`proactive`](.agents/skills/proactive/SKILL.md) | Proactive mode, where the agent owns the task like a senior engineer, does everything it can itself, and stops only on the user's configured stop conditions. Use only when the user types /proactive or asks to turn on proactive mode, or when another skill points you to this file. Never load it on your own initiative. |
| [`product-designer`](.agents/skills/product-designer/SKILL.md) | Senior product designer and customer advocate. Translates goals, vibe, and user needs into screens, components, and controls; decides what matters most on a card or page; reviews UI changes against what users need; critiques screenshots and mocks; and interviews the user to build a page brief. Use when the user asks what a page or component should show or prioritize, what features a page is missing for its audience, whether a UI change still meets user needs, for design feedback, a design review, a crit, "what do you think of this page", "does this look good", "which version is better", UX or UI critique, or to "interview me about this page" or build a page brief. Also use proactively after a change to UI code, before opening a PR, like a reviewer. Replaces `design-crit`. |
| [`ux-wisdom`](.agents/skills/ux-wisdom/SKILL.md) | Shared library of hard-won UX and product design lessons with user psychology (attention, cognitive load, decisions, interaction, notifications, AI trust, shared spaces, accessibility), each with a detection signal and evidence rating. Loaded by product-designer and copy-writer. Use directly when the user asks what research or best practice says about a UX question, e.g. "is the three-click rule real", "how many notifications is too many", "how should AI suggestions show their reasoning". |
| [`idea-assessment`](.agents/skills/idea-assessment/SKILL.md) | Rigorously stress-test a new business or product idea for a solo founder - competitor and graveyard research, core-need diagnosis, time-and-capital-to-MVP, distribution reality check, and a verdict with kill criteria. Use this whenever the user floats a product or business idea, asks "is this a good idea", "would this work", "should I build this", "what do you think of this startup idea", describes a problem they want to build a tool for, asks about market size or competitors for something they might build, or wants to know how long or how much it would take to ship something. |
| [`team`](.agents/skills/team/SKILL.md) | Team mode, where the agent becomes a lead who assembles a standing team of sub-agent personas (choosing each seat's model and effort), then dispatches tasks and questions to it and relays the results. Playbooks by job shape (solo, builder + critic, feature squad, investigation, research, design exploration, audit, sweep, decision, proposal) decide who works and how they talk. Each build task ships one PR; findings come back written. Use only when the user types /team or asks to "put a team on this" or "ask the team". Never load it on your own initiative. |

## Installing a skill

Skills live in `.agents/skills/<skill-name>/` in this repo. Each folder is self-contained: `SKILL.md` plus its references and tests. Installing is just copying a folder into your client's skills directory (Zed: `.agents/skills/`, Claude Code: `.claude/skills/`, other clients: see their docs).

**Add one skill to another project:**

```sh
git clone --depth 1 https://github.com/WillFrasier/wills-skills.git
mkdir -p <your-project>/.agents/skills
cp -r wills-skills/.agents/skills/copy-writer <your-project>/.agents/skills/
```

For Claude Code, use `.claude/skills` in place of `.agents/skills`.

**Install globally (available in all your projects):**

```sh
git clone --depth 1 https://github.com/WillFrasier/wills-skills.git
mkdir -p ~/.agents/skills
cp -r wills-skills/.agents/skills/copy-writer ~/.agents/skills/
```

**Install or update every skill globally from a clone:**

```sh
scripts/install.sh --dry-run   # preview
scripts/install.sh             # all skills
scripts/install.sh bert got-tests   # just these
```

This copies each skill into `~/.agents/skills/` and links it into `~/.claude/skills/`. Rerun it after pulling to get the latest. It keeps your config safe:

- If you edited `references/app-context.md`, it's never overwritten. You get a `diff` command for comparing it with the repo version. Skills with override files (`proactive`) are the exception: their `app-context.md` is shipped defaults, so on update your changed sections move once into `~/.agents/proactive/config.md` and the defaults update.
- It prints each skill's version change and the new `CHANGELOG.md` entries.
- Anything outside the skill folders is yours and never touched: override config, the user model, saved personas, the spend ledger (see below).
- Any other file you edited is backed up to `~/.agents/skills-backups/<timestamp>/` before it's updated.
- Files you added yourself are never touched.
- Skills installed via `npx skills`, and existing entries in `~/.claude/skills/` that aren't this script's links, are skipped.

**Try them in the skills repo itself:** clone this repo and open it as a project in your client. Clients that read `.agents/skills/` pick the skills up automatically.

## After installing a skill

Skills that need product-specific context ship exactly one swappable file, `references/app-context.md`, as a fill-in template. Replace it with your product's context: voice, audience, paths, data sources, brand tokens. It is the only app-specific file in each skill; everything else is product-agnostic. Some skills (e.g. `proactive`) ship working defaults in that file instead of an example; leave it as is and override it from outside the skill (below).

## Your settings for proactive and team

These live outside the skill folders, so updates never touch them:

| File | What it holds |
|---|---|
| `~/.agents/proactive/config.md` | Your overrides for every project: autonomy level, stop conditions, commit and PR behaviour. Copy any `##` section of `proactive/references/app-context.md` here and edit it; it replaces that section, except `## Stop conditions`, which only adds stops to the shipped ones. |
| `<repo>/.agents/proactive/config.md` | The same, for one repo. Wins over the global file. |
| `~/.agents/user-model.md` | How you decide, so the team can predict your answers. Template: `proactive/references/user-model-template.md`. |
| `<repo>/.agents/local/user-model.md` | The same for one repo. `.agents/local/` is kept out of git (`.git/info/exclude`). |
| `~/.agents/team/personas/` | Personas you saved for every project. `<repo>/.agents/team/personas/` holds ones committed with a repo. |
| `~/.agents/proactive/spend.md` | Ledger of paid calls the agents made under the approved spend. |

Autonomy is `med` by default; set `Level: high` under `## Autonomy` in your global config to let the team work found work as a queue and check in only at hard stops or real questions.

## Product design context (product-designer, copy-writer)

These skills share one design folder in your product repo, `./design/` by default:

```
design/
  context.md     product, audience, roles, vocabulary, voice, research links
  pages/         one brief per page, built by product-designer's Interview mode
  wisdom.md      product-specific lessons, which override ux-wisdom
```

`product-designer` offers to create it on first use. Briefs version with the UI they describe, so update a page's brief in the same PR that changes the page. Lessons learned in a session are proposed to `design/wisdom.md` for your approval; a lesson that recurs across products is promoted to `ux-wisdom` by a PR here.

Skills can declare dependencies with `metadata: requires: <skill>` in their frontmatter; `scripts/install.sh` installs them automatically.

## Using a skill

Ask for the job and the matching skill loads; you can also name it directly ("use the copy-writer skill to fix this error message").

## How skills are structured

Each skill follows the same shape:

- **`SKILL.md`** is the interface: frontmatter (`name`, `description`) plus the instructions the agent loads when the skill triggers.
- **`references/`** is the implementation: deeper material the agent reads on demand rather than loading up front.
- **`tests/`** holds example inputs and expected behavior, used to verify a skill still does its job after edits.

## Live evals

`tests/` describes behavior; `test/apps/` measures it with real headless runs, scored against hidden answer keys. Run one before merging a change to `team` or `proactive`, and add a row to its `results.md`.

| Fixture | Measures | Run | Score |
|---|---|---|---|
| [Shelf](test/apps/ts/README.md) (`test/apps/ts`) | `/team` and `proactive` on code: gates, questions to the user, seats, autonomy, stops, planted flaws fixed | `run-stage.sh <1-9>` | `score.sh`, `report.py`; history in `results.md` |
| [PawBox](test/apps/pawbox/README.md) (`test/apps/pawbox`) | answer quality on analysis: team vs solo vs self-critique on a business case | `run.sh solo\|selfcritique\|proposal` | blind grade against `answer-key/key.md`; history in `results.md` |
| [Checkout A/B](test/apps/checkout-ab/README.md) (`test/apps/checkout-ab`) | data-science quality: a buggy A/B readout, team vs solo | `run.sh solo\|team` | blind grade against `answer-key/key.md`; history in `results.md` |

A live run loads the installed skill, not the repo copy, so install the branch first (`scripts/install.sh <skill>`) and reinstall from `main` afterwards. Runs cost real money (about $0.10–1 per Shelf stage).

## Contributing

Want to add a skill? See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
