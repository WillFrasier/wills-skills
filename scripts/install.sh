#!/usr/bin/env bash
# Install or update this repo's skills globally without clobbering user config.
#
# Usage: scripts/install.sh [--dry-run] [skill ...]
#
# Copies .agents/skills/<name>/ into $AGENTS_SKILLS_DIR (default ~/.agents/skills)
# and symlinks each into $CLAUDE_SKILLS_DIR (default ~/.claude/skills).
# A skill's agents/*.md are symlinked into $CLAUDE_AGENTS_DIR (default ~/.claude/agents).
#
# Safety rules:
# - A manifest (.wills-skills-manifest) in each installed skill records the hash
#   of every file as last installed. A file whose hash no longer matches was
#   edited by the user.
# - references/app-context.md is user config: once edited it is never touched.
#   If unedited, it is updated like any other file.
#   Exception: a skill whose SKILL.md reads overrides from ~/.agents/<name>/config.md
#   ships app-context.md as defaults that always update. An edited copy is moved
#   once into that override file (if it doesn't exist yet), then updated.
# - Prints each skill's version change and the new CHANGELOG.md entries.
# - Any other edited file is backed up to $BACKUP_DIR before being updated.
# - Files removed upstream are deleted only if unedited. User-added files stay.
# - Skills managed by `npx skills` (listed in ~/.agents/.skill-lock.json) and
#   existing non-matching entries in the Claude skills dir are left alone.
# - Dependencies declared in a skill's frontmatter (metadata: requires: a, b)
#   are installed too, once each.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_DIR="$REPO_ROOT/.agents/skills"
AGENTS_SKILLS_DIR="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
CLAUDE_SKILLS_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
CLAUDE_AGENTS_DIR="${CLAUDE_AGENTS_DIR:-$HOME/.claude/agents}"
LOCK_FILE="${LOCK_FILE:-$HOME/.agents/.skill-lock.json}"
CONFIG_ROOT="${CONFIG_ROOT:-$HOME/.agents}"
BACKUP_DIR="${BACKUP_DIR:-$HOME/.agents/skills-backups/$(date +%Y%m%d-%H%M%S)}"
MANIFEST=".wills-skills-manifest"
PROTECTED="references/app-context.md"

DRY_RUN=0
SKILLS=()
for arg in "$@"; do
  case "$arg" in
    -n|--dry-run) DRY_RUN=1 ;;
    -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "Unknown option: $arg" >&2; exit 2 ;;
    *) SKILLS+=("$arg") ;;
  esac
done

if [ ${#SKILLS[@]} -eq 0 ]; then
  for d in "$SRC_DIR"/*/; do SKILLS+=("$(basename "$d")"); done
fi

run() { if [ "$DRY_RUN" -eq 1 ]; then echo "    [dry-run] $*"; else "$@"; fi; }
hash_of() { shasum -a 256 "$1" | awk '{print $1}'; }
# Hash recorded for a path in a manifest, or empty.
manifest_hash() { [ -f "$1" ] && awk -v p="$2" '$2 == p {print $1; exit}' "$1" || true; }

in_lock_file() {
  [ -f "$LOCK_FILE" ] || return 1
  python3 - "$LOCK_FILE" "$1" <<'PY'
import json, sys
sys.exit(0 if sys.argv[2] in json.load(open(sys.argv[1])).get("skills", {}) else 1)
PY
}

# Value of a top-level frontmatter key (e.g. version) in a SKILL.md, or empty.
frontmatter() {
  [ -f "$1" ] || return 0
  awk -v k="$2" 'NR == 1 && $0 == "---" { fm = 1; next } fm && $0 == "---" { exit }
    fm && index($0, k ": ") == 1 { sub("^" k ": *", ""); print; exit }' "$1"
}

# CHANGELOG.md lines above the heading for version $2 (all of it if $2 is empty).
changes_since() {
  [ -f "$1" ] || return 0
  awk -v v="$2" 'v != "" && $0 ~ "^## \\[?" v "\\]?( |$)" { exit } NR > 1 && !/^# / { print }' "$1" |
    sed '/^$/d' | sed 's/^/      /'
}

backup() {
  local name="$1" rel="$2"
  run mkdir -p "$(dirname "$BACKUP_DIR/$name/$rel")"
  run cp -p "$AGENTS_SKILLS_DIR/$name/$rel" "$BACKUP_DIR/$name/$rel"
  echo "    backed up edited $rel -> $BACKUP_DIR/$name/$rel"
}

install_skill() {
  local name="$1"
  local src="$SRC_DIR/$name" dest="$AGENTS_SKILLS_DIR/$name"
  local old_manifest="$dest/$MANIFEST" new_manifest
  new_manifest="$(mktemp)"

  if [ ! -f "$src/SKILL.md" ]; then
    echo "!! $name: no SKILL.md in $src, skipping" >&2; return
  fi
  if in_lock_file "$name"; then
    echo "!! $name: managed by 'npx skills' (in $LOCK_FILE), skipping" >&2; return
  fi

  echo "== $name"
  local old_version new_version
  old_version="$(frontmatter "$dest/SKILL.md" version)"
  new_version="$(frontmatter "$src/SKILL.md" version)"
  if [ -n "$new_version" ] && [ ! -f "$dest/SKILL.md" ]; then
    echo "    version $new_version"
  elif [ -n "$new_version" ] && [ "$old_version" != "$new_version" ]; then
    echo "    version ${old_version:-unversioned} -> $new_version"
    changes_since "$src/CHANGELOG.md" "$old_version"
  fi
  # Skills that layer config: app-context.md is shipped defaults, overrides live here.
  local override=""
  grep -q "~/.agents/$name/config.md" "$src/SKILL.md" && override="$CONFIG_ROOT/$name/config.md"
  [ -d "$dest" ] || run mkdir -p "$dest"

  # Copy or update every file from the repo.
  local rel src_hash dest_hash last_hash
  while IFS= read -r rel; do
    src_hash="$(hash_of "$src/$rel")"
    last_hash="$(manifest_hash "$old_manifest" "$rel")"

    if [ ! -e "$dest/$rel" ]; then
      run mkdir -p "$(dirname "$dest/$rel")"
      run cp -p "$src/$rel" "$dest/$rel"
      echo "    added $rel"
      echo "$src_hash  $rel" >> "$new_manifest"
      continue
    fi

    dest_hash="$(hash_of "$dest/$rel")"
    if [ "$dest_hash" = "$src_hash" ]; then
      echo "$src_hash  $rel" >> "$new_manifest"
      continue
    fi

    if [ "$dest_hash" != "$last_hash" ] && [ "$rel" = "$PROTECTED" ] && [ -n "$override" ]; then
      if [ ! -e "$override" ]; then
        run mkdir -p "$(dirname "$override")"
        if [ "$DRY_RUN" -eq 1 ]; then echo "    [dry-run] migrate $rel -> $override"
        else
          note="$(python3 "$REPO_ROOT/scripts/migrate_config.py" "$dest/$rel" "$last_hash" "$REPO_ROOT" ".agents/skills/$name/$rel" "$override")"
          echo "    moved your edits in $rel to $override ($note); it overrides the shipped defaults section by section"
        fi
      else
        echo "    your $rel was edited; your settings belong in $override, which is kept as is"
      fi
      backup "$name" "$rel"
      run cp -p "$src/$rel" "$dest/$rel"
      echo "    updated $rel (shipped defaults)"
      echo "$src_hash  $rel" >> "$new_manifest"
      continue
    fi

    if [ "$dest_hash" != "$last_hash" ] && [ "$rel" = "$PROTECTED" ]; then
      echo "    kept your edited $rel (differs from repo; compare: diff '$dest/$rel' '$src/$rel')"
      # Keep the old hash so the file still reads as user-edited next run.
      [ -n "$last_hash" ] && echo "$last_hash  $rel" >> "$new_manifest"
      continue
    fi

    [ "$dest_hash" != "$last_hash" ] && backup "$name" "$rel"
    run cp -p "$src/$rel" "$dest/$rel"
    echo "    updated $rel"
    echo "$src_hash  $rel" >> "$new_manifest"
  done < <(cd "$src" && find . -type f ! -name .DS_Store | sed 's|^\./||' | sort)

  # Remove files we installed earlier that upstream has dropped, unless edited.
  if [ -f "$old_manifest" ]; then
    while read -r last_hash rel; do
      [ -e "$src/$rel" ] || [ ! -e "$dest/$rel" ] && continue
      if [ "$(hash_of "$dest/$rel")" = "$last_hash" ]; then
        run rm "$dest/$rel"
        echo "    removed $rel (dropped upstream)"
      else
        echo "    kept $rel (dropped upstream, but you edited it)"
      fi
    done < "$old_manifest"
  fi

  if [ "$DRY_RUN" -eq 1 ]; then rm "$new_manifest"; else mv "$new_manifest" "$old_manifest"; fi

  # Expose the skill to Claude Code.
  local link="$CLAUDE_SKILLS_DIR/$name" target="../../.agents/skills/$name"
  [ "$AGENTS_SKILLS_DIR" = "$HOME/.agents/skills" ] || target="$dest"
  if [ -L "$link" ]; then
    local current; current="$(readlink "$link")"
    if [ "$current" != "$target" ] && [ "$current" != "$dest" ]; then
      echo "!! $name: $link already points to $current, leaving it" >&2
    fi
  elif [ -e "$link" ]; then
    echo "!! $name: $link exists and is not a symlink, leaving it" >&2
  else
    run mkdir -p "$CLAUDE_SKILLS_DIR"
    run ln -s "$target" "$link"
    echo "    linked $link -> $target"
  fi

  # Expose the skill's sub-agent definitions, if any, as user-level agents.
  local agent_src agent_file agent_link
  for agent_src in "$src"/agents/*.md; do
    [ -e "$agent_src" ] || continue
    agent_file="$dest/agents/$(basename "$agent_src")"
    agent_link="$CLAUDE_AGENTS_DIR/$(basename "$agent_src")"
    if [ -L "$agent_link" ]; then
      [ "$(readlink "$agent_link")" = "$agent_file" ] || echo "!! $name: $agent_link points elsewhere, leaving it" >&2
    elif [ -e "$agent_link" ]; then
      echo "!! $name: $agent_link exists and is not a symlink, leaving it" >&2
    else
      run mkdir -p "$CLAUDE_AGENTS_DIR"
      run ln -s "$agent_file" "$agent_link"
      echo "    linked $agent_link -> $agent_file"
    fi
  done
  # Drop links to agents this skill no longer ships.
  for agent_link in "$CLAUDE_AGENTS_DIR"/*.md; do
    [ -L "$agent_link" ] || continue
    case "$(readlink "$agent_link")" in
      "$dest/agents/"*) [ -e "$src/agents/$(basename "$agent_link")" ] || {
        run rm "$agent_link"; echo "    unlinked $agent_link (dropped upstream)"; } ;;
    esac
  done
}

# Comma-separated skill names from `metadata: requires:` in a skill's frontmatter.
requires_of() {
  awk '
    NR == 1 && $0 == "---" { fm = 1; next }
    fm && $0 == "---" { exit }
    fm && /^metadata:/ { md = 1; next }
    fm && md && /^[^ ]/ { md = 0 }
    fm && md && /^ +requires:/ { sub(/^ +requires: */, ""); print; exit }
  ' "$SRC_DIR/$1/SKILL.md" | tr ',' '\n' | sed 's/^ *//; s/ *$//' | grep -v '^$' || true
}

INSTALLED=" "
install_with_deps() {
  local name="$1" dep
  case "$INSTALLED" in *" $name "*) return ;; esac
  INSTALLED="$INSTALLED$name "
  if [ -f "$SRC_DIR/$name/SKILL.md" ]; then
    while IFS= read -r dep; do
      [ -n "$dep" ] || continue
      if [ -d "$SRC_DIR/$dep" ]; then
        install_with_deps "$dep"
      else
        echo "!! $name requires $dep, which is not in this repo" >&2
      fi
    done < <(requires_of "$name")
  fi
  install_skill "$name"
}

[ "$DRY_RUN" -eq 1 ] && echo "Dry run: no changes will be made."
for name in "${SKILLS[@]}"; do install_with_deps "$name"; done
[ -d "$BACKUP_DIR" ] && echo "Backups of edited files: $BACKUP_DIR"
exit 0
