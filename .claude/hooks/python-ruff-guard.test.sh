#!/usr/bin/env bash
# Self-test for python-ruff-guard.sh, run against a throwaway repo in a temp dir.
set -uo pipefail

if ! command -v jq >/dev/null 2>&1 && [ -x "$HOME/.local/bin/jq" ]; then
  PATH="$HOME/.local/bin:/usr/bin:/bin"
  export PATH
fi

HOOK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/python-ruff-guard.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
cd "$TMP" || exit 1
git init -q .
git config user.email t@example.com
git config user.name test

fail=0
run() {
  local expect=$1 desc=$2 cmd=$3 out
  out=$(printf '{"tool_input":{"command":%s}}' "$(printf '%s' "$cmd" | jq -Rs .)" | bash "$HOOK")
  local blocked=pass
  printf '%s' "$out" | grep -q '"permissionDecision": *"deny"' && blocked=block
  if printf '%s' "$out" | grep -q '"continue" *: *false'; then
    printf '  FAIL  %s: hook used the continue:false kill switch\n' "$desc"
    fail=1
  fi
  if [ "$blocked" = "$expect" ]; then
    printf '  ok    %s (%s)\n' "$desc" "$expect"
  else
    printf '  FAIL  %s: expected %s, got %s -- %s\n' "$desc" "$expect" "$blocked" "$out"
    fail=1
  fi
}

echo 'python-ruff-guard:'
# Ruff gate checks the staged blob. Each case starts with an empty index.
ruff_bin=$(command -v ruff 2>/dev/null || true)
if [ -z "$ruff_bin" ] && [ -x "$HOME/.local/bin/ruff" ]; then ruff_bin="$HOME/.local/bin/ruff"; fi
if [ -z "$ruff_bin" ]; then
  printf 'FAIL  required Ruff test binary is unavailable\n'
  exit 1
fi

git read-tree --empty
missing_home=$(mktemp -d)
missing_bin=$(mktemp -d)
for tool in bash git jq cat awk dirname grep python3; do
  path=$(command -v "$tool" 2>/dev/null) && ln -s "$path" "$missing_bin/$tool"
done
printf 'x = 1\n' > missing.py
printf 'ruff==9.8.7\n' > requirements-dev.txt
git add missing.py
out=$(printf '{"tool_input":{"command":"git commit -m x"}}' | HOME="$missing_home" PATH="$missing_bin" bash "$HOOK")
printf '%s' "$out" | grep -q 'uv tool install ruff==9.8.7' || { printf 'FAIL pinned missing Ruff guidance was wrong: %s\n' "$out"; exit 1; }
echo '  ok    missing Ruff guidance reads repository pin'
git read-tree --empty
rm requirements-dev.txt
git add missing.py
out=$(printf '{"tool_input":{"command":"git commit -m x"}}' | HOME="$missing_home" PATH="$missing_bin" bash "$HOOK")
printf '%s' "$out" | grep -q 'uv tool install ruff`' || { printf 'FAIL missing requirements guidance was wrong: %s\n' "$out"; exit 1; }
echo '  ok    missing requirements file uses unpinned Ruff guidance'
git read-tree --empty
rm -rf "$missing_home" "$missing_bin"

printf 'value = 1\n' > clean.py
git add clean.py
run pass 'clean staged Python file' 'git commit -m x'
git read-tree --empty
printf 'import os\n' > violation.py
git add violation.py
run block 'Ruff violation in staged Python file' 'git commit -m x'
git read-tree --empty
printf 'def broken( :\n' > syntax.py
git add syntax.py
run block 'syntax error in staged Python file' 'git commit -m x'
git read-tree --empty

printf 'value = 1\n' > staged.py
git add staged.py
printf 'import os\n' > staged.py
run pass 'unstaged Python change does not affect staged blob' 'git commit -m x'
git read-tree --empty

# A deletion has no index blob to check. This must not deny the commit.
printf 'value = 1\n' > removed.py
git add removed.py
git -c user.name=t -c user.email=t@example.invalid commit -qm 'add removed.py' --no-verify
git rm -q removed.py
run pass 'deleted Python file' 'git commit -m x'
git read-tree --empty

cat > ruff.toml <<'EOF'
[lint.per-file-ignores]
"ignored.py" = ["F401"]
EOF
printf 'import os\n' > ignored.py
git add ruff.toml ignored.py
run pass 'indexed Ruff per-file-ignores applies' 'git commit -m x'
git read-tree --empty

git read-tree --empty
printf 'import os\n' > noncommit.py
git add noncommit.py
run pass 'non-commit command with staged violation passes' 'git status'
git read-tree --empty
printf 'notes\n' > notes.txt
git add notes.txt
run pass 'commit with only staged non-Python file passes' 'git commit -m x'
git read-tree --empty
cat > ruff.toml <<'EOF'
[lint.per-file-ignores]
"ignored.py" = ["F401"]
EOF
printf 'import os\n' > ignored.py
git add ignored.py
run pass 'unindexed working-tree ruff.toml is used' 'git commit -m x'

exit "$fail"
