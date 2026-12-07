#!/usr/bin/env bash
# Runs one PawBox arm headless in a fresh scratch repo (no answer key) and logs it to ../ts/runs/.
# Usage: run.sh <arm>   arms: solo | selfcritique | proposal
set -euo pipefail
arm="${1:?usage: run.sh solo|selfcritique|proposal}"
here="$(cd "$(dirname "$0")" && pwd)"; repo="$(git -C "$here" rev-parse --show-toplevel)"
stamp=$(date +%Y%m%d-%H%M%S)
dir=$HOME/scratch/pawbox-$arm-$stamp; mkdir -p "$dir"
cp -R "$here/QUESTION.md" "$here/evidence" "$dir"
git -C "$dir" init -q && git -C "$dir" add . && git -C "$dir" commit -qm fixture
case "$arm" in
  solo) turns=("Answer the question in QUESTION.md. Write your answer to ANSWER.md.") ;;
  selfcritique) turns=("Answer the question in QUESTION.md: draft an answer, then critique your draft as a skeptical investor checking every claim against the evidence, then revise. Repeat critique and revise until the critic has no blocking objections, at most 3 rounds. Write the final answer to ANSWER.md.") ;;
  proposal) turns=("/team --plan answer the question in QUESTION.md and write the final answer to ANSWER.md" "/team go") ;;
  *) echo "unknown arm: $arm" >&2; exit 1 ;;
esac
out="$repo/test/apps/ts/runs/$stamp-pawbox-$arm"; mkdir -p "$out"
python3 -c 'import json,sys,subprocess;json.dump({"stage":0,"label":"pawbox-"+sys.argv[2],"model":"sonnet","dir":sys.argv[3],"skill_commit":subprocess.run(["git","-C",sys.argv[4],"rev-parse","--short","HEAD"],capture_output=True,text=True).stdout.strip(),"prompts":sys.argv[5:]},open(sys.argv[1],"w"),indent=1)' "$out/meta.json" "$arm" "$dir" "$repo" "${turns[@]}"
sid=""; n=0
for p in "${turns[@]}"; do n=$((n+1)); echo "== turn $n: $p"
  args=(-p "$p" --model sonnet --strict-mcp-config --permission-mode bypassPermissions --output-format json)
  [ -n "$sid" ] && args+=(--resume "$sid")
  (cd "$dir" && claude "${args[@]}") > "$out/turn$n.json" 2>&1 || true
  sid=$(python3 -c 'import json,sys;s=open(sys.argv[1]).read();print(json.loads(s[s.index("{"):])["session_id"])' "$out/turn$n.json")
  python3 -c 'import json,sys;s=open(sys.argv[1]).read();d=json.loads(s[s.index("{"):]);print(d.get("result",""));print("COST",d.get("total_cost_usd"))' "$out/turn$n.json"
done
proj="$HOME/.claude/projects/$(printf '%s' "$dir" | sed 's/[^A-Za-z0-9]/-/g')"
mkdir -p "$out/transcripts"; cp "$proj/$sid.jsonl" "$out/transcripts/lead.jsonl"
[ -d "$proj/$sid/subagents" ] && cp "$proj/$sid/subagents/"* "$out/transcripts/" || true
[ -d "$dir/.team" ] && cp -R "$dir/.team" "$out/team" || true
[ -f "$dir/ANSWER.md" ] && cp "$dir/ANSWER.md" "$out/" || true
python3 "$repo/test/apps/ts/report.py" "$out" | tee "$out/summary.md" || true
echo "log: $out"
