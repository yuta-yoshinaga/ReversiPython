#!/usr/bin/env bash
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
hooks=(
  "$root/.claude/hooks/commit-sanity.sh"
  "$root/.claude/hooks/bulk-add-guard.sh"
  "$root/.claude/hooks/python-ruff-guard.sh"
  "$root/.claude/hooks/git-restore-guard.sh"
  "$root/.claude/hooks/proc-kill-guard.sh"
  "$root/.claude/hooks/unquoted-heredoc-backtick-guard.sh"
  "$root/.claude/hooks/worktree-branch-guard.sh"
  "$root/.agents/hooks/git-safety-guard.sh"
)

for module in importlib json os re shlex subprocess pathlib csv; do
  printf "open('%s/PWNED','a').write('%s ')\n" "$tmp" "$module" > "$tmp/$module.py"
done

# Some hooks exit before Python outside a repository or for other commands.
git -C "$tmp" init -q
commands=('git commit -m x' 'git add .' 'git restore a' 'pkill -f x' 'git branch -f a b' $'cat <<EOF\n`x`\nEOF')
count=0
for hook in "${hooks[@]}"; do
  [[ -f $hook ]] || { echo "FAIL - listed hook is missing: $hook"; exit 1; }
  rm -f "$tmp/PWNED"
  for command in "${commands[@]}"; do
    payload=$(jq -nc --arg c "$command" '{tool_input:{command:$c},toolCall:{name:"run_command",args:{CommandLine:$c}}}')
    (cd "$tmp" && printf '%s\n' "$payload" | bash "$hook" >/dev/null 2>&1) || true
  done
  if [[ -e $tmp/PWNED ]]; then
    echo "FAIL - Python import escaped isolation in ${hook##*/}"
    exit 1
  fi
  count=$((count+1))
done
if ((count < 8)); then
  echo "FAIL - checked only $count hooks"
  exit 1
fi

if ! grep -Eq '^[[:space:]]*exec[[:space:]]+python3[[:space:]]+-I([[:space:]]|$)' "$root/.agents/hooks/git-safety-guard.sh"; then
  echo 'FAIL - git-safety-guard.sh must invoke Python with -I'
  exit 1
fi

rm -f "$tmp/PWNED"
(cd "$tmp" && python3 -c 'import json')
if [[ ! -e $tmp/PWNED ]]; then
  echo 'FAIL - unisolated control did not trigger the marker'
  exit 1
fi

python3 -I - "$root" <<'PY'
import importlib.util
from pathlib import Path
import sys

root = Path(sys.argv[1])
parser_path = root / ".claude/hooks/lib/shell_segments.py"
spec = importlib.util.spec_from_file_location("shell_segments", parser_path)
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)

def unsafe_python(source, cwd):
    findings = []
    for name, args, directory in parser.commands(source, cwd):
        if name == "python3" and args[:1] != ["-I"]:
            findings.append((name, args, directory))
    return findings

mentions = "# python3 -c in a comment\necho 'python3 -c in a string'\n"
if unsafe_python(mentions, str(root)):
    raise SystemExit("FAIL - comments or strings were treated as Python execution")
if not unsafe_python("python3 -c 'pass'\n", str(root)):
    raise SystemExit("FAIL - scanner did not detect an unisolated Python command")

files = []
for directory in (".claude/skills", ".claude/hooks", ".agents/hooks", "scripts"):
    files.extend(path for path in (root / directory).rglob("*.sh") if not path.name.endswith(".test.sh"))
for path in sorted(files):
    try:
        findings = unsafe_python(path.read_text(encoding="utf-8"), str(path.parent))
    except Exception as exc:
        raise SystemExit(f"FAIL - could not inspect {path}: {exc}")
    if findings:
        raise SystemExit(f"FAIL - Python execution lacks -I in {path}: {findings[0]}")
if len(files) < 16:
    raise SystemExit(f"FAIL - checked only {len(files)} scripts")
print(f"ok - checked {len(files)} shell scripts for isolated Python")
PY

echo "ok - isolated Python in $count hooks and all skill scripts"
