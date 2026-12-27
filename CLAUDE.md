# ReversiPython

## Overview

ReversiPython is a Django Reversi application. The browser sends commands to `/FrontController`; game rules live in the standard-library-only `reversi/model/` package. Game state is stored in the Django session with `PickleSerializer` (see `reversiPython/settings.py`). Django's session app uses SQLite for session storage; `db.sqlite3` is tracked, so do not commit changes caused by starting the app or running migrations.

## Required tools

- Python 3.8 or later for the model tests (CI runs 3.8 and 3.12). `runtime.txt` still declares Python 3.6.15, which nothing here tests.
- Django 2.2.28, whitenoise 3.3.1, and setuptools are sufficient to start/check the app. `requirements.txt` cannot be installed as written because `django-toolbelt==0.0.1` is unavailable on PyPI.
- Development tools are listed in `requirements-dev.txt` (created alongside this guide).

## Commands

```sh
./test.sh                 # Legacy model tests; optionally pass module names
make test-harness         # Tests for scripts/run_tests.py
make test                 # Legacy model tests
make lint                 # ruff check .
make coverage             # Coverage gate
make hooks-test           # Claude hook tests
```

`python manage.py test reversi` discovers zero tests (Python 3.12 reports `NO TESTS RAN`); use `./test.sh` instead. `reversi/model/` needs no Django dependency.

## Architecture

- `templates/reversi/index.html` loads the browser code in `static/reversi/js/`. The JavaScript posts commands to `/FrontController`.
- `reversi/urls.py` routes `/FrontController` to `reversi/views.py:frontController`.
- `frontController` loads or creates `ReversiPlay` in the session, attaches `reversi/FrontController.py:FrontController` as its delegate, and dispatches the posted command.
- `reversi/model/ReversiPlay.py` runs game actions. Its delegate calls collect drawing and UI callbacks in `FrontController`.
- `views.py` returns those callbacks as JSON; the browser JavaScript executes them.
- `reversi/model/` contains board, play, setting, history, and analysis logic. CPU moves use randomness.

## Testing

The six legacy print-based suites under `reversi/test/` are run by `./test.sh` through `scripts/run_tests.py`. Each case prints `OK` or `NG`; the runner checks failures, expected case counts, and unexpected test files. Update its expected-count table when adding cases. Run the harness tests after changing the runner. Coverage for `reversi/model` is about 78%; `ReversiPlay.py` is the main low-coverage file. CPU move selection is random, so arrange board states directly in tests rather than relying on a chosen CPU move.

## Self-review checklist

1. Run tests for the changed scope with `./test.sh [Module...]` and/or `make test-harness`.
2. Run `make lint` and `make coverage` when relevant.
3. Check that legacy test cases assert outcomes before printing `OK`.
4. Review the diff and confirm documented paths and method names exist.

## Git workflow

- `develop` is the default branch and the target for pull requests.
- A push to `master` creates a tag and GitHub Release through `.github/workflows/release-tag.yml`.
- Push and merge require an explicit instruction from the user in that session.
- `db.sqlite3` is tracked. Do not commit changes made by startup or migration commands.

## Commit message format

Use Conventional Commits: `<type>[optional scope]: <description>`. Use a lowercase imperative description without a trailing period. Common types include `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, and `chore`. Mark breaking changes with `!` or a `BREAKING CHANGE:` footer.

## Core principles

- Find the root cause and keep changes focused.
- Use TDD and add or update unit tests with implementation changes.
- Keep tests deterministic and make failures clear.
- Do not import Django from `reversi/model/`.

## Skill routing

- Coverage analysis and improvement: `coverage-gate` skill.
- Preparing and landing a pull request: `land-pr` skill; verify gates and merge only with an explicit instruction.
- Demonstrating that a test catches a regression: `mutation-proof` skill.
- Reviewing tests for assertions that pass without checking behavior: `vacuous-test-hunter` agent.
- Python development rules: `.claude/rules/python.md`.
