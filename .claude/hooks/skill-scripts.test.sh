#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
PASS=0 FAIL=0
check() { local n=$1 e=$2; shift 2; local r=0; "$@" >"$TMP/out" 2>&1 || r=$?; if [ "$r" -eq "$e" ]; then echo "ok - $n"; PASS=$((PASS+1)); else echo "FAIL - $n (expected $e, got $r)"; cat "$TMP/out"; FAIL=$((FAIL+1)); fi; }
repo="$TMP/repo"; mkdir -p "$repo/.claude/skills/coverage-gate/scripts" "$repo/.claude/skills/land-pr/scripts" "$repo/.claude/skills/mutation-proof/scripts" "$repo/reversi/model" "$repo/scripts" "$repo/reversi/test" "$TMP/bin"
cp "$ROOT/.claude/skills/coverage-gate/scripts/coverage-gate.sh" "$repo/.claude/skills/coverage-gate/scripts/"
cp "$ROOT/.claude/skills/land-pr/scripts/merge-gate.sh" "$repo/.claude/skills/land-pr/scripts/"
cp "$ROOT/.claude/skills/mutation-proof/scripts/mutate.sh" "$repo/.claude/skills/mutation-proof/scripts/"
cat > "$repo/scripts/run_tests.py" <<'PYCODE'
import json,sys,os
print('ok ReversiPointTest (2 cases)')
if '--json' in sys.argv:
 p=sys.argv[sys.argv.index('--json')+1]
 pct=int(os.environ.get('COVER_PCT','80'))
 json.dump({'totals':{'percent_covered':pct},'files':{'reversi/model/base.py':{'summary':{'percent_covered':pct}}}},open(p,'w'))
PYCODE
cat > "$TMP/bin/git" <<'GITCODE'
#!/usr/bin/env bash
case "$1" in
 rev-parse) [[ "${*: -1}" == missing-base\^\{commit\} ]] && exit 1; echo abc;;
 diff) [[ ${GIT_CHANGED:-0} == 1 ]] && echo reversi/model/base.py; [[ ${GIT_NONMODEL:-0} == 1 ]] && echo scripts/run_tests.py; [[ ${GIT_DELETED:-0} == 1 ]] && echo reversi/model/deleted.py;;
 ls-files) [[ ${GIT_NO_TRACKED:-0} == 1 || "$*" == *--others* ]] || echo reversi/model/base.py;;
 *) exit 0;;
esac
GITCODE
cat > "$TMP/bin/python3" <<'PYCODE'
#!/usr/bin/env bash
if [[ "$1" == -c ]]; then [[ "$*" == *"import coverage"* ]] && exit 0; exec /usr/bin/python3 "$@"; fi
exec /usr/bin/python3 "$@"
PYCODE
cat > "$TMP/bin/coverage" <<'SHCODE'
#!/usr/bin/env bash
exit 0
SHCODE
chmod +x "$TMP/bin/git" "$TMP/bin/python3" "$TMP/bin/coverage"
echo 'def sample(): return True' > "$repo/reversi/model/base.py"
coverage="$repo/.claude/skills/coverage-gate/scripts/coverage-gate.sh"
check 'coverage no changes still measures' 0 env PATH="$TMP/bin:$PATH" bash "$coverage"
grep -q '^coverage-gate: PASS$' "$TMP/out" && { echo 'ok - no changes measured coverage'; PASS=$((PASS+1)); } || { echo 'FAIL - no changes measurement'; FAIL=$((FAIL+1)); }
check 'coverage no changes below floor fails' 1 env PATH="$TMP/bin:$PATH" COVER_PCT=74 bash "$coverage"
cat > "$repo/scripts/run_tests.py" <<'PYCODE'
import json,sys,os
p=sys.argv[sys.argv.index('--json')+1]
json.dump({'totals':{'percent_covered':int(os.environ.get('COVER_PCT','80'))},'files':{} if os.environ.get('COVER_NO_DATA') else {'reversi/model/base.py':{'summary':{'percent_covered':int(os.environ.get('COVER_PCT','80'))}}}},open(p,'w'))
raise SystemExit(int(os.environ.get('COVER_RC','0')))
PYCODE
check 'coverage 80 percent passes' 0 env PATH="$TMP/bin:$PATH" GIT_CHANGED=1 COVER_PCT=80 bash "$coverage"
check 'coverage below 75 percent fails' 1 env PATH="$TMP/bin:$PATH" GIT_CHANGED=1 COVER_PCT=74 bash "$coverage"
check 'failed tests fail regardless of coverage' 1 env PATH="$TMP/bin:$PATH" GIT_CHANGED=1 COVER_RC=1 bash "$coverage"
check 'changed non-model file is excluded' 0 env PATH="$TMP/bin:$PATH" GIT_NONMODEL=1 bash "$coverage"
check 'deleted model file is excluded' 0 env PATH="$TMP/bin:$PATH" GIT_DELETED=1 bash "$coverage"
check 'changed model file without coverage fails' 1 env PATH="$TMP/bin:$PATH" GIT_CHANGED=1 COVER_NO_DATA=1 bash "$coverage"
check 'zero tracked model files exits 2' 2 env PATH="$TMP/bin:$PATH" GIT_NO_TRACKED=1 bash "$coverage"
check 'missing base exits 2' 2 env PATH="$TMP/bin:$PATH" bash "$coverage" missing-base
cat > "$TMP/bin/gh" <<'GHCODE'
#!/usr/bin/env bash
case "$1 $2" in
 'pr view')
   if [[ "$*" == *headRefOid* ]]; then echo "$GH_SHA"
   elif [[ "$*" == *reviews* ]]; then jq -r "${*: -1}" <<< '{"reviews":[{"body":"review text"}]}'
   elif [[ "$*" == *comments* ]]; then jq -r "${*: -1}" <<< '{"comments":[]}'
   else echo 0; fi;;
 'pr checks') case "$GH_MODE" in failgh) exit 7;; pending) echo '[{"bucket":"pending"}]';; failing) echo '[{"bucket":"fail"}]';; cancel) echo '[{"bucket":"cancel"}]';; eight) echo '[{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"}]';; skip) echo '[{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"skipping"}]';; *) echo '[{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"},{"bucket":"pass"}]';; esac;;
 api\ *) jq -r "${*: -1}" <<< '[{"path":"internal/domain/Reversi.go","line":42,"user":{"login":"reviewer"}}]';;
esac
GHCODE
chmod +x "$TMP/bin/gh"
merge="$repo/.claude/skills/land-pr/scripts/merge-gate.sh"
check 'merge gate ten green passes' 0 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=green bash "$merge" 1 abc
env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=green bash "$merge" 1 abc >"$TMP/gate.out" 2>&1 || true
grep -Fq '1 PR review(s)' "$TMP/gate.out" && { echo 'ok - PR review count shown'; PASS=$((PASS+1)); } || { echo 'FAIL - PR review count missing'; FAIL=$((FAIL+1)); }
grep -Fq 'inline: internal/domain/Reversi.go:42 reviewer' "$TMP/gate.out" && { echo 'ok - inline path and line shown'; PASS=$((PASS+1)); } || { echo 'FAIL - inline path and line missing'; FAIL=$((FAIL+1)); }
check 'merge gate pending blocks' 1 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=pending bash "$merge" 1 abc
check 'merge gate failing blocks' 1 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=failing bash "$merge" 1 abc
check 'merge gate cancel blocks' 1 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=cancel bash "$merge" 1 abc
check 'merge gate eight checks blocks' 1 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=eight bash "$merge" 1 abc
check 'merge gate skipping check does not count toward ten' 1 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=skip bash "$merge" 1 abc
check 'merge gate SHA mismatch blocks' 1 env PATH="$TMP/bin:$PATH" GH_SHA=wrong GH_MODE=green bash "$merge" 1 abc
check 'merge gate gh failure blocks' 1 env PATH="$TMP/bin:$PATH" GH_SHA=abc GH_MODE=failgh bash "$merge" 1 abc
mutate="$repo/.claude/skills/mutation-proof/scripts/mutate.sh"; printf 'state = "ORIGINAL"\n' > "$TMP/sample.py"
check 'mutation PROVEN' 0 bash "$mutate" "$TMP/sample.py" ORIGINAL MUTATED -- bash -c 'grep -q ORIGINAL "$1"' _ "$TMP/sample.py"
grep -q ORIGINAL "$TMP/sample.py" && { echo 'ok - mutation restores after PROVEN'; PASS=$((PASS+1)); } || { echo 'FAIL - mutation restoration'; FAIL=$((FAIL+1)); }
check 'mutation NOT PROVEN' 1 bash "$mutate" "$TMP/sample.py" ORIGINAL MUTATED -- true
if grep -q ORIGINAL "$TMP/sample.py" && ! grep -q MUTATED "$TMP/sample.py"; then echo 'ok - mutation restores file after NOT PROVEN'; PASS=$((PASS+1)); else echo 'FAIL - mutation restores file after NOT PROVEN'; FAIL=$((FAIL+1)); fi
check 'mutation BROKEN BASELINE' 1 bash "$mutate" "$TMP/sample.py" ORIGINAL MUTATED -- bash -c 'grep -q ORIGINAL "$1" || exit 1'
printf 'ORIGINAL ORIGINAL\n' > "$TMP/twice.py"
check 'mutation duplicate literal aborts' 3 bash "$mutate" "$TMP/twice.py" ORIGINAL MUTATED -- true
[ "$(cat "$TMP/twice.py")" = 'ORIGINAL ORIGINAL' ] && { echo 'ok - duplicate literal unchanged'; PASS=$((PASS+1)); } || { echo 'FAIL - duplicate literal changed'; FAIL=$((FAIL+1)); }
echo "$PASS passed, $FAIL failed"; [ "$FAIL" -eq 0 ]
