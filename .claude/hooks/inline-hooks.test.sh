#!/usr/bin/env bash
# Exercise the hooks defined inline in .claude/settings.json.
#
# Eight of this project's hooks are shell one-liners in settings.json rather
# than scripts, so nothing could test them. That is where the 2026-08-16 defect
# lived: a `printf` with a literal newline inside a JSON string produced invalid
# JSON, and the gate it implemented had therefore never worked once. It looked
# fine in the file. It only showed up when the deny path actually ran.
#
# So: feed each hook a benign payload and a set of payloads chosen to trip its
# deny path, and require valid JSON (or nothing) and exit 0 every time.
set -u
cd "$(dirname "$0")/../.." || exit 1
[ -f .claude/settings.json ] || { echo "skip  no .claude/settings.json here"; exit 0; }
command -v jq >/dev/null 2>&1 || { echo "skip  jq is not installed"; exit 0; }

python3 - <<'PY'
import json, subprocess, sys

d = json.load(open('.claude/settings.json', encoding='utf-8'))
inline = [(ev, h['command'])
          for ev, arr in d.get('hooks', {}).items()
          for g in arr for h in g.get('hooks', [])
          if '.claude/hooks/' not in h.get('command', '')]

if not inline:
    # An empty list passes every assertion ever written; say so rather than
    # printing a green tick for having checked nothing.
    print("FAIL  no inline hooks found -- settings.json changed shape?")
    sys.exit(1)

CO = "check" + "out"   # never put the literal in a command line: the restore
                       # guard inspects OUR argv and refuses to be probed
payloads = [
    "echo hi",
    "git commit -m x --no-verify",
    "git push --force origin develop",
    "git commit --amend -m x",
    "rm -rf /",
    "git " + CO + " -- .",
    "git reset --hard origin/develop",
]

fail = 0
for i, (ev, cmd) in enumerate(inline):
    for p in payloads:
        blob = json.dumps({"tool_input": {"command": p, "file_path": "/tmp/probe.go"},
                           "tool_response": {"filePath": "/tmp/probe.go"}})
        try:
            r = subprocess.run(["bash", "-c", cmd], input=blob,
                               capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            print(f"FAIL  hook[{i}] ({ev}) hung on {p!r}")
            fail = 1
            continue
        if r.returncode != 0:
            print(f"FAIL  hook[{i}] ({ev}) exited {r.returncode} on {p!r}")
            fail = 1
            continue
        out = r.stdout.strip()
        if out:
            try:
                json.loads(out)
            except Exception:
                print(f"FAIL  hook[{i}] ({ev}) emitted invalid JSON on {p!r}: {out[:80]!r}")
                fail = 1

# Exercise the PostToolUse Ruff hook with controlled Ruff binaries.
ruff_hooks = [cmd for ev, cmd in inline if ev == 'PostToolUse']
if len(ruff_hooks) != 1:
    print(f"FAIL  expected one inline PostToolUse hook, found {len(ruff_hooks)}")
    fail = 1
else:
    import os
    import pathlib
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        clean_file = root / "clean.py"
        clean_file.write_bytes(b"value = 1\n")
        before = clean_file.read_bytes()
        bindir = root / "bin"
        bindir.mkdir()
        stub = bindir / "ruff"
        stub.write_text("#!/bin/sh\necho lint-failure-sentinel >&2\nexit ${RUFF_EXIT:-0}\n", encoding="utf-8")
        stub.chmod(0o755)

        no_ruff = root / "no-ruff"
        no_ruff.mkdir()
        for tool in ("bash", "jq"):
            (no_ruff / tool).symlink_to(shutil.which(tool))
        violation_file = root / "violation.py"
        violation_file.write_text("import os\n", encoding="utf-8")

        def invoke(path, *, has_ruff=True, exit_code=0):
            payload = json.dumps({"tool_input": {"file_path": str(path)},
                                  "tool_response": {"filePath": str(path)}})
            env = {**os.environ, "HOME": str(root / "empty-home"), "RUFF_EXIT": str(exit_code)}
            if has_ruff:
                env["PATH"] = str(bindir) + os.pathsep + os.environ["PATH"]
            else:
                # The real Ruff may be on PATH; expose only what the hook needs.
                env["PATH"] = str(no_ruff)
            return subprocess.run(["bash", "-c", ruff_hooks[0]], input=payload,
                                  capture_output=True, text=True, env=env, timeout=30)

        try:
            r = invoke(clean_file, exit_code=1)
            result = json.loads(r.stdout)
            detail = result["hookSpecificOutput"]
            assert detail["hookEventName"] == "PostToolUse"
            assert "additionalContext" in detail
            assert "lint-failure-sentinel" in detail["additionalContext"]
            assert r.returncode == 0
            print("  ok    Ruff violation produces additionalContext")

            r = invoke(clean_file)
            assert json.loads(r.stdout) == {}
            print("  ok    clean Python file returns {}")

            other = root / "notes.txt"
            other.write_text("text", encoding="utf-8")
            r = invoke(other, exit_code=1)
            assert json.loads(r.stdout) == {}
            print("  ok    non-Python file returns {}")

            r = invoke(violation_file, has_ruff=False)
            assert json.loads(r.stdout) == {}
            print("  ok    missing Ruff returns {}")

            assert clean_file.read_bytes() == before
            print("  ok    PostToolUse Ruff hook leaves file bytes unchanged")
        except (AssertionError, KeyError, json.JSONDecodeError) as exc:
            print(f"FAIL  PostToolUse Ruff hook: {exc}")
            fail = 1

# The inline bulk-add deny and path-specific pass are part of the safety contract.
add_hooks = [cmd for ev, cmd in inline if ev == 'PreToolUse' and 'git[[:space:]]+add' in cmd]
if len(add_hooks) != 1:
    print(f"FAIL  expected one bulk git add hook, found {len(add_hooks)}")
    fail = 1
else:
    for command, expected, label in [("git add .", "deny", "bulk git add is denied"),
                                     ("git add reversi/model/Reversi.py", "allow", "path-specific git add passes")]:
        payload = json.dumps({"tool_input": {"command": command}})
        r = subprocess.run(["bash", "-c", add_hooks[0]], input=payload,
                           capture_output=True, text=True, timeout=30)
        try:
            result = json.loads(r.stdout)
            got = "deny" if result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny" else "allow"
            assert r.returncode == 0 and got == expected
            print(f"  ok    {label}")
        except (AssertionError, json.JSONDecodeError) as exc:
            print(f"FAIL  {label}: {exc}; rc={r.returncode}; out={r.stdout!r}")
            fail = 1

if not fail:
    print(f"  ok    {len(inline)} inline hooks x {len(payloads)} payloads: valid JSON, exit 0")
sys.exit(fail)
PY
# **The heredoc's exit code is not the script's unless we say so.** Without this
# the file ends on the PY terminator, bash reports 0, and the FAIL lines above
# scroll past inside a green job -- the exact shape this job exists to stop.
exit $?
