# Team skill audit (2026-12-20, architect, read-only, branch copy)

## Q1. The design rule is broken in about 10 places

Seat and phase rules that belong in playbooks currently sit in SKILL.md core, the agent files or the index:
- Release-engineer critic: SKILL.md:102 and index.md:11,27. It can't be disabled. test_index.py:57 locks it in, and CHANGELOG:74-76 says it was put in core on purpose.
- Scout seat: SKILL.md:28,90.
- Expert lookups: SKILL.md:94.
- Type modifiers: index.md:43-58.
- Define and Sign-off named in core: SKILL.md:92,211,219,223 and status.py:454.
- pm and code-reviewer fall back to the lead: personas/index.md:12,17.
- Solo's dev seat: SKILL.md:18.
- Default developer in assemble: SKILL.md:104.
- Sizing rule: SKILL.md:114.
- Fresh-review rules: SKILL.md:197,221.
- Mandatory consults: protocol.md:42-45 and the agent files.
- Tier floors by persona: index.md:87.
- sweep.md:10 has the lead writing code, which contradicts SKILL.md:18.

## Q2. Anti-drift coverage is thin

Only scoped-build and feature-squad find existing conventions first and pass them to workers:
- solo and builder-critic: no conventions step; at size S the lead reviews.
- research: no reviewer.
- investigation: no reviewer, and no lookup of prior incidents or runbooks.
- decision: the judge ignores past decisions.
- proposal: the skeptic doesn't check voice or house style.
- design-exploration: no visual-system step; review happens at L only.
- audit and sweep: no yardstick.

There are no playbooks for copy or marketing, image generation, or ops. No persona owns "find the conventions first and write them down".

## Q3. Why the h01 lead skipped to one builder, ranked

1. proactive is read first and says "Do it yourself", and nothing says team's role rules win.
2. `--go do` with no live team is ambiguous.
3. The required steps are buried at SKILL.md:80-180, after the budget text.
4. Solo at size S looks the same as skipping the process.

Proposed fixes:
- start.py builds .team/, the roster (from the playbook's tables), tier.py output and the plan line, and prints a gate the lead must paste.
- A PreToolUse hook blocks spawns before a plan line exists, and blocks lead edits outside .team/.
- proactive gets a precedence line.
- Define `--go`: no waiting, same steps.

## Q4. Guardrail tests proposed

- core-allowlist: no persona, phase or seat names in core or scripts.
- conformance-row in every playbook.
- briefs carry conventions.md.
- fresh review at every size.
- no lead-as-judge.
- no duplicated trigger rules.
- persona Conformance field.
- scenario coverage tags.
- start.py fixture.
