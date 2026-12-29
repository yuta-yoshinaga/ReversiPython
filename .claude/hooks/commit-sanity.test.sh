#!/usr/bin/env bash
# Self-test for commit-sanity.sh, run against a throwaway repo in a temp dir.
#
# Every case comes in a pair: one input that must be blocked and one that must
# not. A guard tested only on the failing input passes just as happily when it
# blocks everything, which would get it switched off within a day.
set -uo pipefail

# Keep jq available for the tests while simulating an environment without
# Ruff in the dedicated missing-Ruff case below.
if ! command -v jq >/dev/null 2>&1 && [ -x "$HOME/.local/bin/jq" ]; then
  PATH="$HOME/.local/bin:/usr/bin:/bin"
  export PATH
fi

HOOK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/commit-sanity.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

cd "$TMP" || exit 1
git init -q .
git config user.email t@example.com
git config user.name test

fail=0
# run <expect: block|pass> <description> <command>
run() {
  local expect=$1 desc=$2 cmd=$3 out
  out=$(printf '{"tool_input":{"command":%s}}' "$(printf '%s' "$cmd" | jq -Rs .)" | bash "$HOOK")
  local blocked=pass
  # A guard denies one tool call; it must never use the `continue:false` kill
  # switch, which ends the whole turn and whose stopReason is never shown to
  # Claude. Assert the shape, not just "something was refused".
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

echo 'commit-sanity:'

run pass 'non-commit command is ignored' 'git status'
printf 'tracked fixture\n' > README.md
git add README.md
run pass 'message containing -a is allowed' 'git commit -m "add all files"'
run pass 'message containing -a flag is allowed' 'git commit -m "fix -a flag"'
run pass 'attached message with a is allowed' 'git commit -mmessage'
run pass 'short attached message with a is allowed' 'git commit -m"message a"'
run pass 'tracked path used as option value is allowed' 'git commit --author README.md -m x'
run pass 'amend remains allowed' 'git commit --amend --no-edit'
run pass 'chained push after commit is allowed' 'git commit -m x && git push'
run block 'commit in bash -c is denied' "bash -c 'git commit -am x'"
run block 'commit with attached redirection is denied' 'git commit>/dev/null -am x'
run block 'commit after timeout is denied' 'timeout 60 git commit -am x'
run block 'commit after sudo user switch is denied' 'sudo -u nobody git commit -am x'
run block 'commit in command substitution is denied' 'out="$(git commit -am x 2>&1)"'
run block 'commit in trap is denied' "trap 'git commit -am x' EXIT"
other_for_cd="$(mktemp -d)"
git -C "$other_for_cd" init -q
run pass 'commit after cd to unrelated repository is allowed' "cd $other_for_cd && git commit -am x"
rm -rf "$other_for_cd"
run pass 'commit words in heredoc body are ignored' $'cat <<\'EOF\'\ngit commit -am x\nEOF'
run pass 'commit words in quotes are ignored' 'echo "git commit -am x"'
run pass 'heredoc commit message is allowed' 'git commit -m "$(cat <<'"'"'EOF'"'"'
body
EOF
)"'
# Something stays staged here, so only the bypass check can deny these.
run block 'commit -a is denied' 'git commit -a -m x'
run block 'commit -am is denied' 'git commit -am x'
run block 'commit -qam is denied' 'git commit -qam x'
run block 'commit --all is denied' 'git commit --all -m x'
run block 'commit --include is denied' 'git commit -i -m x'
run block 'commit --include long option is denied' 'git commit --include -m x'
run block 'commit --only is denied' 'git commit --only -m x'
run block 'commit --patch is denied' 'git commit -p -m x'
run block 'commit --patch long option is denied' 'git commit --patch -m x'
run block 'commit message then path is denied' 'git commit -m x README.md'
run block 'commit separator then path is denied' 'git commit -m x -- README.md'

# Every command segment is checked for implicit-index and path-limited commits.
run block 'commit after git add is denied' 'git add x && git commit -a -m m'
run block 'commit after cd is denied' 'cd sub && git commit -a -m m'
run block 'commit after git -C is denied' 'git -C sub commit -a -m m'
run block 'commit after git -c is denied' 'git -c user.name=x commit -am m'
run block 'commit inside a conditional is denied' 'if true; then git commit -am m; fi'
run block 'commit after semicolon is denied' 'git status; git commit --all -m m'
run block 'git global option with value before commit is denied' 'git -C sub commit -a -m m'
run pass 'non-leading safe commit only gets bypass checks' 'git status; git commit -m x'
run pass 'quoted commit text is not a command' 'git commit -m "x" && echo "git commit -a"'
run pass 'quoted commit text in message is not a command' 'git commit -m "use git commit -a"'
run block 'tracked path as detached sign value is denied' 'git commit -S README.md -m m'
run block 'tracked path after -u is denied' 'git commit -u README.md -m m'
run pass 'bare sign option consumes no following message option' 'git commit -S -m m'
run pass 'attached -uno is safe' 'git commit -uno'
mkdir -p sub
printf 'tracked in sub\n' > sub/tracked.txt
git add sub/tracked.txt
run block 'tracked path lookup honors git -C' 'git -C sub commit -m m tracked.txt'
run block 'tracked path lookup honors cd' 'cd sub && git commit -m m tracked.txt'
run pass 'cd inside a subshell does not leak out' '(cd sub && ls); git commit -m x tracked.txt'
run block 'path after a subshell is looked up at the top' '(cd sub && ls); git commit -m x README.md'
run pass 'attached message with a and u is allowed' 'git commit -m"fix usage"'
run pass 'attached message with p and S is allowed' 'git commit -m"apply Setup"'
run pass 'attached amend message is allowed' 'git commit --amend -m"improve startup" && git push'
run block 'all flag before an attached message is denied' 'git commit -am"fix usage"'
run block 'all flag before a sign flag is denied' 'git commit -aS -m x'

# The guard runs before the command is approved, so it must never replay
# options that make git execute something.
marker="$PWD/executed-by-hook"
printf '#!/bin/sh\ntouch "%s"\n' "$marker" > evil.sh
chmod +x evil.sh
run block 'injected config still denies a tracked path' "git -c core.fsmonitor=$PWD/evil.sh commit -m x README.md"
run block 'location options still find a tracked path' 'git --git-dir=.git --work-tree . commit -m x README.md'
git config core.fsmonitor "$PWD/evil.sh"
run block 'repository fsmonitor is not run by the lookup' 'git -C . commit -m x README.md'
git config --unset core.fsmonitor
if [ -e "$marker" ]; then
  printf '  FAIL  the guard executed a command taken from its input\n'
  fail=1
else
  printf '  ok    the guard executes nothing from its input\n'
fi
rm -f evil.sh "$marker"

# The staging rule belongs to this repository, not to unrelated ones.
other="$(mktemp -d)"
git -C "$other" init -q
printf 'x\n' > "$other/o.txt"
git -C "$other" add o.txt
run pass 'git -C into an unrelated repository' "git -C $other commit -am x"
run pass 'cd into an unrelated repository' "cd $other && git commit -am x"
run pass 'path commit in an unrelated repository' "cd $other && git commit -m x o.txt"
run block 'commit here after one in an unrelated repository' "git -C $other commit -am x; git commit -am x"
rm -rf "$other"

# --- empty index ---------------------------------------------------------
git read-tree --empty
run block 'commit with nothing staged' 'git commit -m "x"'
run block 'unparseable commit with nothing staged' "git commit -m 'x"
run pass  'commit in another repository ignores this index' 'git -C /elsewhere commit -m x'
nopy="$(mktemp -d)"
for tool in bash git jq cat awk dirname grep; do ln -s "$(command -v "$tool")" "$nopy/$tool"; done
saved_path=$PATH; PATH=$nopy
run block 'index checks do not depend on python3' 'git commit -m "x"'
PATH=$saved_path; rm -rf "$nopy"
run pass  'amend with nothing staged' 'git commit --amend --no-edit'
run pass  'explicit --allow-empty' 'git commit --allow-empty -m "x"'

# --- clean staged content (false-positive control) ------------------------
printf 'const a = 1;\n' > clean.txt
cat > underline.md <<'EOF'
Heading
=======

Body text with <<< and >>> in prose.
EOF
git add clean.txt underline.md
run pass 'clean staged content, incl. a Markdown === underline' 'git commit -m "x"'

# --- option parsing edge cases --------------------------------------------
run block '-am with a multi-line message' $'git commit -am "title\n\nbody"'
run pass  'multi-line message'            $'git commit -m "title\n\nbody -a line"'
run pass  'message equal to a tracked path' 'git commit -qm clean.txt'
run pass  'next line is another command'  $'git commit -m x\nls -a clean.txt'

# --- conflict markers -----------------------------------------------------
# Written with printf rather than a heredoc on purpose. A heredoc puts the marker at column 0
# of THIS file, and this file gets committed like any other -- the guard would then block every
# commit that touches its own test. The fixture on disk is byte-identical either way; only the
# test source differs, and here no line begins with a marker.
printf '<<<<<<< HEAD\nconst a = 1;\n=======\nconst a = 2;\n>>>>>>> feature\n' > conflicted.txt
git add conflicted.txt
run block 'staged conflict markers' 'git commit -m "x"'

# Prefix settings and quoted non-ASCII paths must not hide staged markers.
# Each case stages only its own file: a leftover conflict would hide a miss.
git read-tree --empty
git config diff.noprefix true
git add conflicted.txt
run block 'conflict marker with diff.noprefix enabled' 'git commit -m x'
git config --unset diff.noprefix
git read-tree --empty
printf '<<<<<<< HEAD\n' > '天気.txt'
git add '天気.txt'
run block 'conflict marker in a non-ASCII path' 'git commit -m x'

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
# Shared shell lexer regressions.
printf 'lexer fixture\n' > lexer-fixture.txt
git add lexer-fixture.txt
run block 'continued -a option' $'git commit -m x \\\n  -a'
run block 'commit all after command substitution heredoc' $'git commit -am "$(cat <<\'EOF\'\nx\nEOF\n)"'
run block 'commit all before trailing comment' "git commit -a -m x # don't"
run pass 'commit message contains -a-looking words' 'git commit -m "fix" # update other.md now'
run pass 'attached -u value does not become -a' 'git commit -m x -uall'
run pass 'attached -S value does not become -a' 'git commit -m x -Skeyid'
run pass 'commit message substitution heredoc content' $'git commit -m "$(cat <<\'EOF\'\nit\'\'s "quoted" -a other.md\nEOF\n)"'
run pass 'commit output redirection pipeline' 'git commit -m x 2>&1 | tail -3'

exit "$fail"
