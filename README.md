# wills-skills

A collection of agent skills.

## Skills

Click a skill for its docs: its README where it has setup or settings, otherwise its `SKILL.md`.

| Skill | What it does |
|---|---|
| [`proactive`](.agents/skills/proactive/README.md) | The agent owns a task end to end and asks only real questions or at hard stops (money, production, privacy, legal). `/proactive` |
| [`team`](.agents/skills/team/README.md) | A lead assembles a team of sub-agent experts, runs tasks and questions through it, and ships one PR per task. `/team` |
| [`bert`](.agents/skills/bert/README.md) | One task end to end: spec, code, review, test, PR. |
| [`senior-pr-reviewer`](.agents/skills/senior-pr-reviewer/SKILL.md) | Blunt senior review of a branch or diff: problems only. |
| [`got-tests`](.agents/skills/got-tests/SKILL.md) | Decides whether a diff has enough unit tests and names the missing ones. |
| [`product-designer`](.agents/skills/product-designer/README.md) | What a page should show, design reviews and crits, page briefs. |
| [`copy-writer`](.agents/skills/copy-writer/SKILL.md) | UI copy: headlines, CTAs, errors, microcopy. |
| [`ux-wisdom`](.agents/skills/ux-wisdom/SKILL.md) | Evidence-rated UX lessons, used by product-designer and copy-writer. |
| [`idea-assessment`](.agents/skills/idea-assessment/SKILL.md) | Stress-tests a product or business idea and gives a verdict with kill criteria. |
| [`ad-research`](.agents/skills/ad-research/SKILL.md) | Audience research for ads: communities, pain points, product proof. |
| [`ad-copy`](.agents/skills/ad-copy/SKILL.md) | Reddit ad copy from an ad-research brief, in three rounds. |
| [`ad-design`](.agents/skills/ad-design/SKILL.md) | Canva designs for Reddit ads from approved copy. |
| [`ad-render`](.agents/skills/ad-render/SKILL.md) | Finished ad images at exact platform sizes, with a visual QA gate. |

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

- If you edited `references/app-context.md`, it's never overwritten. You get a `diff` command for comparing it with the repo version. Skills that ship working defaults there (e.g. `proactive`) are the exception: your edits move once into that skill's override file and the defaults update.
- It prints each skill's version change and the new `CHANGELOG.md` entries.
- Anything outside the skill folders is yours and never touched: override config, the user model, saved personas, the spend ledger (see each skill's README).
- Any other file you edited is backed up to `~/.agents/skills-backups/<timestamp>/` before it's updated.
- Files you added yourself are never touched.
- Skills installed via `npx skills`, and existing entries in `~/.claude/skills/` that aren't this script's links, are skipped.

**Try them in the skills repo itself:** clone this repo and open it as a project in your client. Clients that read `.agents/skills/` pick the skills up automatically.

## After installing a skill

Skills that need product-specific context ship exactly one swappable file, `references/app-context.md`, as a fill-in template. Replace it with your product's context: voice, audience, paths, data sources, brand tokens. It is the only app-specific file in each skill; everything else is product-agnostic. Some skills (e.g. `proactive`) ship working defaults in that file instead of an example; leave it as is and override it from outside the skill, as that skill's README explains.

## Using a skill

Ask for the job and the matching skill loads; you can also name it directly ("use the copy-writer skill to fix this error message").

## How skills are structured

Each skill follows the same shape:

- **`SKILL.md`** is the interface: frontmatter (`name`, `description`) plus the instructions the agent loads when the skill triggers.
- **`references/`** is the implementation: deeper material the agent reads on demand rather than loading up front.
- **`tests/`** holds example inputs and expected behavior, used to verify a skill still does its job after edits.
- **`README.md`** (optional) is for people: setup, settings and files the skill keeps outside its folder.

Skills can declare dependencies with `metadata: requires: <skill>` in their frontmatter; `scripts/install.sh` installs them automatically.

## Live evals

`tests/` describes behavior; `test/apps/` measures it with real headless runs, scored against hidden answer keys. Run one before merging a change to `team` or `proactive`, and add a row to its `results.md`.

| Fixture | Measures | Run | Score |
|---|---|---|---|
| [Shelf](test/apps/ts/README.md) (`test/apps/ts`) | `/team` and `proactive` on code: gates, questions to the user, seats, autonomy, stops, planted flaws fixed | `run-stage.sh <1-10>` | `score.sh`, `report.py`; history in `results.md` |
| [PawBox](test/apps/pawbox/README.md) (`test/apps/pawbox`) | answer quality on analysis: team vs solo vs self-critique on a business case | `run.sh solo\|selfcritique\|proposal` | blind grade against `answer-key/key.md`; history in `results.md` |
| [Checkout A/B](test/apps/checkout-ab/README.md) (`test/apps/checkout-ab`) | data-science quality: a buggy A/B readout, team vs solo | `run.sh solo\|team` | blind grade against `answer-key/key.md`; history in `results.md` |

A live run loads the installed skill, not the repo copy, so install the branch first (`scripts/install.sh <skill>`) and reinstall from `main` afterwards. Runs cost real money (about $0.10–1 per Shelf stage).

## Contributing

Want to add a skill? See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
