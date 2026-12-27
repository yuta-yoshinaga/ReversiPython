---
trigger: always_on
---
# Python Development Rules

- `reversi/model/` uses tab indentation. Do not autoformat these files; match the surrounding indentation.
- Ruff checks E9 and F only; there is no formatter.
- Follow TDD: write a failing test, make it pass, then refactor.
- Run Django application tests with `python manage.py test reversi`; run legacy model tests with `./test.sh [Module...]`.
- Session state is encoded as JSON by `reversi/session_state.py`.
- Legacy tests use print-form `OK`/`NG`. Print `OK` only after a condition has been checked.
- Keep tests deterministic. Build board states directly with `Reversi.setMasuStsForcibly`; do not rely on random CPU moves.
- Do not import Django from `reversi/model/`.
- Remove confirmed dead code when encountered.
