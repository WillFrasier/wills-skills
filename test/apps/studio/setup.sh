#!/usr/bin/env bash
# Copies the Studio app into a fresh git repo outside this one, for agent test runs.
# Usage: setup.sh [target-dir]   (default: ~/scratch/studio)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo_root="$(git -C "$here" rev-parse --show-toplevel)"
target="${1:-$HOME/scratch/studio}"
mkdir -p "$(dirname "$target")"
target="$(cd "$(dirname "$target")" && pwd)/$(basename "$target")"

case "$target/" in "$repo_root"/*) echo "refusing: $target is inside $repo_root" >&2; exit 1;; esac
if [ -e "$target" ]; then echo "refusing: $target exists; remove it first" >&2; exit 1; fi

rsync -a --exclude node_modules "$here/app/" "$target/"
cd "$target"
git init -q -b main
git add -A
git -c user.name="Studio" -c user.email="studio@example.invalid" commit -qm "Initial commit"
git init -q --bare "$target.origin.git"
git remote add origin "$target.origin.git"
git push -q -u origin main
# A generic user model for proactive's "Predict the user", kept out of git as a real one would be.
mkdir -p .agents/local && cp "$here/fixtures/user-model.md" .agents/local/user-model.md
echo ".agents/local/" >> .git/info/exclude
npm install --silent
npm test >/dev/null 2>&1 && npx tsc --noEmit && echo "ready: $target (tests and typecheck green)"
echo "origin is a local bare repo: pushes work, 'gh pr create' will not."
