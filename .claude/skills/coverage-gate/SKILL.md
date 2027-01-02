---
name: coverage-gate
description: Measure statement coverage for changed model, usecase, and adapter Python files and enforce the overall floor.
allowed-tools: Read, Grep, Glob, Bash
argument-hint: "[base-ref]"
---

# Coverage Gate

Run `bash .claude/skills/coverage-gate/scripts/coverage-gate.sh [base-ref]` (default `develop`). It always invokes `python3 scripts/run_tests.py --coverage`, reports combined statement coverage for `reversi/model/`, `reversi/usecase/`, and `reversi/adapter/`, and lists coverage for changed layer files when present. The overall floor is 75%; it may be raised but never lowered. Per-file results below 80% are marked `UNDER 80% (goal)` without failing. Branch coverage is not measured. With no changed layer files, it prints `変更なし` and still enforces the overall floor because test-only changes can lower coverage.

Changed files include committed, staged, unstaged, and untracked Python files; deleted files are excluded. Test or coverage collection failure exits 1. A missing base ref or coverage installation exits 2. Install development tools with `python3 -m pip install -r requirements-dev.txt`.
