---
name: mutation-proof
description: Prove Python tests detect a targeted code change by running it once with a literal mutation and again after restoration.
allowed-tools: Read, Grep, Glob, Bash
argument-hint: "<file> <old-literal> <new-literal> -- <test command...>"
---

# Mutation Proof

Use this after adding a test that claims to cover a branch:

```bash
bash .claude/skills/mutation-proof/scripts/mutate.sh reversi/model/ReversiPoint.py 'self.__x = x' 'self.__x = x + 1' -- python3 scripts/run_tests.py ReversiPointTest
```

Choose a mutation that breaks the behavior asserted by the test. The literal must match exactly once; zero or multiple matches abort. The script restores the original file before the second run and on interruption.

`PROVEN` means the mutated run failed and the restored run passed. `NOT PROVEN` means the test passed under mutation. `BROKEN BASELINE` means the restored test failed. More than the default three `FAIL ` lines triggers a collateral failure warning. Mutation runs also disable bytecode writes and use an isolated `PYTHONPYCACHEPREFIX`, so stale `__pycache__` files cannot mask the edit. Set `MUTATION_MAX_FAILURES` to change that threshold.
