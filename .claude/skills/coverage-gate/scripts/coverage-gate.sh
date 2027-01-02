#!/usr/bin/env bash
set -uo pipefail
PYTHON=${PYTHON:-python3}
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"
cd "$ROOT"
BASE=${1:-develop}
FLOOR=75 # Raise this floor when coverage improves; never lower it.
if ! git rev-parse --verify --quiet "${BASE}^{commit}" >/dev/null; then
  echo "coverage-gate: base ref does not exist: $BASE" >&2
  exit 2
fi
tracked=$(git ls-files | grep -E "^reversi/(model|usecase|adapter)/.*\.py$" || true)
if [ -z "$tracked" ]; then
  echo "coverage-gate: no tracked model, usecase, or adapter Python files; check target configuration." >&2
  exit 2
fi
if ! "$PYTHON" -c 'import coverage' >/dev/null 2>&1; then
  echo "coverage-gate: install with '$PYTHON' -m pip install -r requirements-dev.txt" >&2
  exit 2
fi
changed=$( { git diff --name-only "${BASE}...HEAD"; git diff --name-only; git diff --cached --name-only; git ls-files --others --exclude-standard; } | sort -u | sed '/^$/d')
layer_changed=$(printf '%s\n' "$changed" | grep -E '^reversi/(model|usecase|adapter)/.*\.py$' | while IFS= read -r f; do [ -f "$f" ] && printf '%s\n' "$f"; done || true)
if [ -z "$layer_changed" ]; then echo '変更なし'; fi
json=$(mktemp)
trap 'rm -f "$json"' EXIT
"$PYTHON" scripts/run_tests.py --coverage --json "$json"
rc=$?
if [ "$rc" -ne 0 ]; then echo 'coverage-gate: tests or coverage collection failed'; exit 1; fi
"$PYTHON" - "$json" "$layer_changed" "$FLOOR" <<'PY'
import json, sys
from pathlib import Path
report=json.loads(Path(sys.argv[1]).read_text())
files=report.get("files", {})
total=report.get("totals", {}).get("percent_covered", 0)
print("== Python statement coverage ==")
print("model, usecase, and adapter overall: {:.2f}%".format(total))
missing=False
for name in sys.argv[2].splitlines():
    key=next((k for k in files if k.endswith(name)), None)
    if key is None:
        print("  {}: NO COVERAGE DATA".format(name))
        missing=True
        continue
    pct=files[key].get("summary", {}).get("percent_covered", 0)
    suffix=" UNDER 80% (goal)" if pct < 80 else ""
    print("  {}: {:.2f}%{}".format(name, pct, suffix))
if missing or total < float(sys.argv[3]):
    print("coverage-gate: FAIL (floor {}%)".format(sys.argv[3]))
    sys.exit(1)
print("coverage-gate: PASS")
PY
