#!/usr/bin/env bash
# Check staged Python blobs with Ruff before commits.
# This repository-specific guard is separate because commit-sanity.sh is a shared copy.
set -uo pipefail
cd "$(git rev-parse --show-toplevel)" || exit 1

payload=$(cat)
cmd=$(printf '%s' "$payload" | jq -r '.tool_input.command // ""')

case "$cmd" in
  git\ commit*) ;;
  *) echo '{}'; exit 0 ;;
esac

# Check staged Python blobs, never working-tree files. Materialize the index
# under their original relative paths so Ruff discovers the same configuration.
py_files=$(git -c core.fsmonitor=false diff --cached --name-only --diff-filter=d -- '*.py')
if [ -n "$py_files" ]; then
  ruff_bin=$(command -v ruff 2>/dev/null || true)
  if [ -z "$ruff_bin" ] && [ -x "$HOME/.local/bin/ruff" ]; then
    ruff_bin="$HOME/.local/bin/ruff"
  fi
  if [ -z "$ruff_bin" ]; then
    ruff_pin=$(awk '/^ruff==[0-9A-Za-z.]+$/ { print substr($0, 7); exit }' requirements-dev.txt 2>/dev/null || true)
    if [ -n "$ruff_pin" ]; then ruff_install="uv tool install ruff==$ruff_pin"; else ruff_install="uv tool install ruff"; fi
    jq -nc --arg install "$ruff_install" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:("Blocked: staged Python files cannot be checked because Ruff is not installed. Install it with `" + $install + "`.")}}'
    exit 0
  fi

  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' EXIT
  while IFS= read -r -d '' file; do
    [ -n "$file" ] || continue
    mkdir -p "$tmpdir/$(dirname "$file")"
    if ! git show ":$file" >"$tmpdir/$file"; then
      jq -nc --arg file "$file" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:("Blocked: could not read staged Python blob: " + $file)}}'
      exit 0
    fi
  done < <(git -c core.fsmonitor=false diff --cached --name-only --diff-filter=d -z -- '*.py')

  if git ls-files --error-unmatch -- ruff.toml >/dev/null 2>&1; then
    if ! git show :ruff.toml >"$tmpdir/ruff.toml"; then
      jq -nc '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:"Blocked: could not read indexed ruff.toml."}}'
      exit 0
    fi
  elif [ -f ruff.toml ]; then
    cp ruff.toml "$tmpdir/ruff.toml"
  fi

  if ! (cd "$tmpdir" && "$ruff_bin" check --no-cache .) >"$tmpdir/ruff-output" 2>&1; then
    reason=$(cat "$tmpdir/ruff-output")
    jq -nc --arg reason "$reason" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:("Blocked: staged Python files failed Ruff or could not be verified:\n" + $reason)}}'
    exit 0
  fi
  rm -rf "$tmpdir"
  trap - EXIT
fi

echo '{}'
