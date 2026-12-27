# ReversiPython

## Overview

ReversiPython is a Django Reversi application. The browser sends commands to `/FrontController`; game rules live in the standard-library-only `reversi/model/` package. Game state is stored in the Django session with `PickleSerializer` (see `reversiPython/settings.py`). Django's session app uses SQLite for session storage; `db.sqlite3` is tracked, so do not commit changes caused by starting the app or running migrations.

## Required tools

- Python 3.8 or later for the model tests (CI runs 3.8 and 3.12). `runtime.txt` still declares Python 3.6.15, which nothing here tests.
- The app runs with Python 3.8 and dependencies installed from `requirements.txt`. Django 2.2 has not been verified on Python 3.12; CI's App Check runs `manage.py check` and `scripts/smoke-app.sh` on Python 3.8, checking the home page, static assets, and a CSRF-protected game move in a temporary copy.
- Ruff and coverage, pinned in `requirements-dev.txt`. The hooks also need jq and python3. Install Ruff with `uv tool install ruff==0.17.8`; without it, commits with staged Python files are blocked.

## Commands

```sh
./test.sh                                  # All model tests
./test.sh ReversiPointTest                 # One suite
python3 -m unittest scripts/test_run_tests.py  # Tests for scripts/run_tests.py
PYTHON=<app venv>/bin/python scripts/smoke-app.sh  # Temporary-copy application smoke check
ruff check .
bash .claude/skills/coverage-gate/scripts/coverage-gate.sh  # Needs coverage; set PYTHON to use a venv
for t in .claude/hooks/*.test.sh; do bash "$t" || echo "FAIL $t"; done  # Run after editing .claude/
```

The Makefile wraps these as `test`, `test-harness`, `lint`, `coverage`, and `hooks-test` for machines that have `make`.

For development, set `DEBUG = True` in the git-ignored `reversiPython/local_settings.py` and start the server with `bash runserver.sh`.

`python manage.py test reversi` discovers zero tests (Python 3.12 reports `NO TESTS RAN`); use `./test.sh` instead. `reversi/model/` needs no Django dependency.

## Architecture

- `templates/reversi/index.html` loads the browser code in `static/reversi/js/`. The JavaScript posts commands to `/FrontController`.
- `reversi/urls.py` routes `/FrontController` to `reversi/views.py:frontController`.
- `frontController` loads or creates `ReversiPlay` in the session, attaches `reversi/FrontController.py:FrontController` as its delegate, and dispatches the posted command.
- `reversi/model/ReversiPlay.py` runs game actions. Its delegate calls collect drawing and UI callbacks in `FrontController`.
- `views.py` returns those callbacks as JSON; the browser JavaScript executes them.
- `reversi/model/` contains board, play, setting, history, and analysis logic. CPU moves use randomness.

## Testing

The six legacy print-based suites under `reversi/test/` are run by `./test.sh` through `scripts/run_tests.py`. Each case prints `OK` or `NG`; the runner checks failures, expected case counts, and unexpected test files. Update its expected-count table when adding cases. Run the harness tests after changing the runner. Statement coverage for `reversi/model` is about 78%, with a gate floor of 75% and a goal of 80%; `ReversiPlay.py` is the main low-coverage file. Cases that print `OK` without checking a condition still exist (`ReversiPlayTest` 11-22, `ReversiTest` 22, 23, 25-27); do not add more. CPU move selection is random, so arrange board states directly in tests rather than relying on a chosen CPU move.

## Self-review checklist

1. Run tests for the changed scope with `./test.sh [Module...]` and, after changing the runner, its unit tests.
2. Run `ruff check .` and the coverage gate.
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
