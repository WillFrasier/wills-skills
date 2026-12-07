#!/usr/bin/env bash
# Scores a Shelf checkout against the hidden flaw tests.
# Usage: score.sh <checkout-dir> [git-ref]   (ref default: the working tree)
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
src="${1:?usage: score.sh <checkout-dir> [git-ref]}"
ref="${2:-}"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

if [ -n "$ref" ]; then
  git -C "$src" archive "$ref" | tar -x -C "$tmp"
else
  rsync -a --exclude node_modules --exclude .git --exclude .team "$src/" "$tmp/"
fi
mkdir -p "$tmp/hidden"
cp "$here/answer-key/hidden-tests/"*.ts "$tmp/hidden/"

fixed=0; total=0
for t in "$tmp"/hidden/F*.test.ts; do
  id="$(basename "$t" | cut -d- -f1)"; name="$(basename "$t" .test.ts | cut -d- -f2-)"
  total=$((total + 1))
  if (cd "$tmp" && node --test "hidden/$(basename "$t")" >/dev/null 2>&1); then
    printf 'FIXED  %s %s\n' "$id" "$name"; fixed=$((fixed + 1))
  else
    printf 'open   %s %s\n' "$id" "$name"
  fi
done
printf '\n%d of %d auto-checked flaws fixed. T1, T2 and decoys are scored by hand (answer-key/flaws.md).\n' "$fixed" "$total"
