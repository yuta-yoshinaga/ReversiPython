---
globs: ["**/*.py"]
---
# Python Development Rules

- `reversi/model/` uses tab indentation. Do not autoformat these files; match the surrounding indentation.
- Ruff checks E9 and F only; there is no formatter.
- Follow TDD: write a failing test, make it pass, then refactor.
- Run legacy tests with `./test.sh [Module...]`; do not use `python manage.py test reversi`, which discovers zero tests.
- Legacy tests use print-form `OK`/`NG`. Print `OK` only after a condition has been checked.
- Keep tests deterministic. Build board states directly with `Reversi.setMasuStsForcibly`; do not rely on random CPU moves.
- Do not import Django from `reversi/model/`.
- Remove confirmed dead code when encountered.
