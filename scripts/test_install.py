#!/usr/bin/env python3
"""Upgrade test for scripts/install.sh in a throwaway HOME.

Installs the skills from an older commit, makes the edits a user would make,
then installs from this checkout and checks nothing of the user's is lost.

Usage: scripts/test_install.py [old-commit]   (default: e239b50, before layered config)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OLD = sys.argv[1] if len(sys.argv) > 1 else "e239b50"


def check(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")
    print(f"ok  {msg}")


def install(repo, env, *skills):
    r = subprocess.run(["bash", str(repo / "scripts/install.sh"), *skills], capture_output=True, text=True, env=env)
    check(r.returncode == 0, f"install from {repo.name} exits 0" + ("" if r.returncode == 0 else f": {r.stderr}"))
    return r.stdout + r.stderr


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    home = d / "home"
    env = {**os.environ, "HOME": str(home),
           "AGENTS_SKILLS_DIR": str(home / ".agents/skills"),
           "CLAUDE_SKILLS_DIR": str(home / ".claude/skills"),
           "CLAUDE_AGENTS_DIR": str(home / ".claude/agents"),
           "LOCK_FILE": str(home / ".agents/.skill-lock.json"),
           "BACKUP_DIR": str(home / "backups"),
           "CONFIG_ROOT": str(home / ".agents")}
    old = d / "old"
    old.mkdir()
    subprocess.run(f"git -C '{REPO}' archive {OLD} | tar -x -C '{old}'", shell=True, check=True)

    install(old, env, "team", "copy-writer")
    skills = home / ".agents/skills"
    ctx = skills / "proactive/references/app-context.md"
    check(ctx.exists(), "old install placed proactive (a dependency of team)")

    # The user's edits under the old layout.
    # An edit inside the old stop list, which predates the privacy stops.
    old_text = ctx.read_text()
    assert "## Stop conditions" in old_text and "Privacy, legal" not in old_text
    ctx.write_text(old_text.replace("## Stop conditions\n", "## Stop conditions\n\n- MY RULE: never touch the billing folder.\n", 1))
    cw = skills / "copy-writer/references/app-context.md"
    cw.write_text("MY PRODUCT VOICE\n")
    persona = home / ".agents/team/personas/game-balance.md"
    persona.parent.mkdir(parents=True)
    persona.write_text("# Persona: Game balance\n")
    model = home / ".agents/user-model.md"
    model.write_text("# User model\n- VERY SIMPLY.\n")
    added = skills / "team/references/my-notes.md"
    added.write_text("mine\n")

    out = install(REPO, env, "team", "copy-writer")
    for name in ("team", "proactive", "copy-writer"):
        link = home / ".claude/skills" / name
        check(link.is_symlink() and (link / "SKILL.md").exists(), f"{name} linked into the Claude skills dir")
    check((home / ".claude/agents/team-end-user.md").is_symlink(), "team-end-user agent linked")
    override = home / ".agents/proactive/config.md"
    shipped = REPO / ".agents/skills/proactive/references/app-context.md"
    check(override.exists() and "MY RULE" in override.read_text(), "edited app-context.md moved to ~/.agents/proactive/config.md")
    check(override.read_text().count("\n## ") == 1, "only the changed section moved; the rest keeps tracking new defaults")
    check("## Autonomy" not in override.read_text(), "unchanged sections not copied")
    check("## Stop conditions" in override.read_text(), "the edited section is the one moved")
    defaults = ctx.read_text()
    check("Stop conditions are the exception: they are a floor" in defaults and "Privacy, legal" in defaults,
          "shipped privacy stops still apply: override stops only add")
    check(defaults.index("## Autonomy levels") > defaults.index("## Autonomy\n") and "$5 per task" in
          defaults.split("## Autonomy levels")[1].split("\n## ")[0], "spend caps sit outside ## Autonomy, so a Level override keeps them")
    check(ctx.read_text() == shipped.read_text(), "proactive app-context.md now the shipped defaults")
    check(any("MY RULE" in p.read_text() for p in (home / "backups").rglob("app-context.md")), "old edited copy also backed up")
    check(cw.read_text() == "MY PRODUCT VOICE\n", "non-layered skill keeps its edited app-context.md")
    check(persona.read_text() == "# Persona: Game balance\n", "saved persona untouched")
    check(model.read_text().endswith("VERY SIMPLY.\n"), "user model untouched")
    check(added.exists(), "user-added file inside a skill untouched")
    pv = next(l.split(":", 1)[1].strip() for l in (REPO / ".agents/skills/proactive/SKILL.md").read_text().splitlines() if l.startswith("version:"))
    check(f"version unversioned -> {pv}" in out, "prints version change")
    check("Autonomy levels" in out, "prints new changelog entries")
    check((skills / "proactive/scripts/spend.py").exists(), "new files installed")

    override.write_text(override.read_text() + "\n## Autonomy\n\nLevel: high\n")
    out2 = install(REPO, env, "team", "copy-writer")
    check("moved your edited" not in out2 and "backed up" not in out2, "second run is quiet: nothing moved or backed up")
    check("Level: high" in override.read_text(), "override file never rewritten by the installer")
    check("version" not in out2, "no version line when unchanged")

    # An override exists already and the defaults file is edited again: override wins, defaults restored.
    ctx.write_text("EDITED AGAIN\n")
    install(REPO, env, "proactive")
    check("EDITED AGAIN" not in override.read_text(), "existing override not replaced by a later edit")
    check(ctx.read_text() == shipped.read_text(), "defaults restored, edit kept only in the backup")

print("ok")
