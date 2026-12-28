#!/usr/bin/env bash
# Copies the potluck app into a fresh git repo. Usage: setup.sh <target-dir>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
target="$1"
if [ -e "$target" ]; then echo "refusing: $target exists" >&2; exit 1; fi
mkdir -p "$target"
cp -R "$here/app/." "$target/"
cd "$target"
git init -q -b main
git add -A
git -c user.name="Potluck" -c user.email="potluck@example.invalid" commit -qm "Initial commit"
npm test >/dev/null
