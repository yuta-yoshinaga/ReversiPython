# ReversiPython

## Overview

ReversiPython is a Django Reversi application. The browser sends commands to `/FrontController`; game rules live in the standard-library-only `reversi/model/` package. Game state is stored as JSON-compatible data by `reversi/session_state.py`. Django's session app uses SQLite for session storage; `python manage.py migrate` creates the git-ignored `db.sqlite3`.

## Required tools

- Python 3.12 or later for the application; model tests run on Python 3.12 and 3.14.
- The app runs on Python 3.12 with dependencies installed from `requirements.txt`; CI App Check uses a CI-only `SECRET_KEY` and checks the app and smoke flow.
- Ruff and coverage, pinned in `requirements-dev.txt`. The hooks also need jq and python3. Install Ruff using the version in `requirements-dev.txt`; without it, commits with staged Python files are blocked.

## Commands

```sh
./test.sh                                  # All model tests
./test.sh ReversiPointTest                 # One suite
python3 -m unittest scripts/test_run_tests.py  # Tests for scripts/run_tests.py
PYTHON=<app venv>/bin/python scripts/smoke-app.sh  # Temporary-copy application smoke check
python -m unittest discover -s e2e  # Browser tests; needs requirements-e2e.txt and playwright install chromium
scripts/shared-page.sh check               # Verify the shared reversigo page assets
scripts/shared-hooks.sh check              # Compare the shared hooks with the repo-standards commit they came from
ruff check .
bash .claude/skills/coverage-gate/scripts/coverage-gate.sh  # Needs coverage; set PYTHON to use a venv
for t in .claude/hooks/*.test.sh; do bash "$t" || echo "FAIL $t"; done  # Run after editing .claude/
```

The Makefile wraps these as `test`, `test-harness`, `lint`, `coverage`, and `hooks-test` for machines that have `make`.

For development, set `DEBUG = True` in the git-ignored `reversiPython/local_settings.py` and start the server with `bash runserver.sh`.

Outside development, settings require `SECRET_KEY` in the environment. Run Django application tests with `SECRET_KEY=test python manage.py test reversi` (`--parallel 6` is faster). `reversi/test_replies.py` plays nine games and the refused commands through the view, and compares the status, the cookie and the bytes of every reply with `reversi/fixtures/replies.json`; `UPDATE_REPLIES=1` records them again; run the model tests with `./test.sh`. `reversi/model/` needs no Django dependency.

## Architecture

- The page is shared with reversigo. Do not edit `static/reversi/{js,css,images,fonts}` directly; fix it in reversigo, then run `scripts/shared-page.sh sync <tag>`. CI job Shared Page runs `scripts/shared-page.sh check`. The site-specific page is `templates/reversi/index.html`.
- `templates/reversi/index.html` loads the browser code in `static/reversi/js/`. The JavaScript posts commands to `/FrontController`.
- `reversi/urls.py` routes `/FrontController` to `reversi/views.py:frontController`.
- Invalid input to `/FrontController` returns HTTP 400.
- `frontController` validates input, reads the session then the `reversi-game` cookie, and delegates game operations to `reversi/usecase/interactor.py:Interactor`. Without a readable game, `reversiPlay`, `reset`, `redraw` and `undo` return 409 without saving a game; `resume` continues an unfinished game when mode, opponent strength, player color and board size match, applying changes to assist, speed and end animation.
- `reversi/model/ReversiPlay.py` runs game actions. `reversi/usecase/interactor.py` temporarily connects the presenter as its delegate.
- `reversi/adapter/json_presenter.py` collects drawing and UI callbacks as JSON; the browser JavaScript executes them.
- `reversi/model/` contains board, play, setting, and history logic, and uses only the Python standard library. CPU search uses a fixed work budget, and ties are random.
- `reversi/usecase/` coordinates game operations using the model. `reversi/adapter/` builds page replies using the use case and model. HTTP, sessions, cookies, and input validation stay in `views.py`, `session_state.py`, `game_cookie.py`, `setting_input.py`, and `urls.py`.
- `reversi/session_state.py` stores version 2 settings, colored moves, the board, and play flags as compact JSON; restore loads the board directly and rebuilds derived board data.
- The agent safety hooks listed in `.claude/hooks/shared-hooks.manifest` are copies from [repo-standards](https://github.com/yuta-yoshinaga/repo-standards). Fix them there, not here. `scripts/shared-hooks.conf` names the commit; to move to another commit on its `main` branch, run `scripts/shared-hooks.sh sync <40-digit SHA>` and read the diff. CI job Hook Tests fails when a copy differs. Put checks that only this repository needs in a separate hook, such as `python-ruff-guard.sh`.

## Testing

The six legacy print-based suites under `reversi/test/` are run by `./test.sh` through `scripts/run_tests.py`. Each case prints `OK` or `NG`; the runner checks failures, expected case counts, and unexpected test files. Update its expected-count table when adding cases. Run the harness tests after changing the runner. Statement coverage for `reversi/model/`, `reversi/usecase/`, and `reversi/adapter/` is measured together, with a gate floor of 75% and a goal of 80%. Print `OK` only after checking a condition. CPU move selection is random, so arrange board states directly in tests rather than relying on a chosen CPU move.

## Self-review checklist

1. Run tests for the changed scope with `./test.sh [Module...]` and, after changing the runner, its unit tests.
2. Run `ruff check .` and the coverage gate.
3. Check that legacy test cases assert outcomes before printing `OK`.
4. Review the diff and confirm documented paths and method names exist.

## Git workflow

- `develop` is the default branch and the target for pull requests.
- A push to `master` creates a tag and GitHub Release through `.github/workflows/release-tag.yml`.
- A push to `develop` builds the Doxygen API docs and publishes them to GitHub Pages through `.github/workflows/api-docs.yml`; the generated HTML is not tracked. Any Doxygen warning fails the build, so describe every new class, method, parameter, member variable and constant in `reversi/`. For a one-line description use `## …` above the line or `##< …` after it; Doxygen does not read `# !<` in Python.
- To build them locally, install Graphviz and the Doxygen version named in that workflow, run `(cd Doxygen && doxygen Doxyfile.doxy)`, and open `Doxygen/html/index.html`. Class relationship lines appear only for members annotated with imported class types; `scripts/check_api_docs.py` checks that those lines are present.
- Render deploys `master` to `reversipython` when a push changes a file in `buildFilter` in `render.yaml`: `requirements.txt`, `.python-version`, `manage.py`, `wsgi.py`, `gunicorn.conf.py`, `reversi/` except its tests, `reversiPython/`, `static/` and `templates/`. When the build or the running site starts using another file, add it to `buildFilter` and to this list; a missing file is skipped without an error. Do not set the filters in the Render dashboard: the Blueprint sync overwrites them from `render.yaml` on `develop`, so merging a change of that file to `develop` changes production settings. Render reads the Python version from `.python-version`.
- Push and merge require an explicit instruction from the user in that session.

## Updates

Renovate (`renovate.json`) opens update PRs against `develop` on Monday mornings (Asia/Tokyo), at least seven days after a release. Pip patch/minor updates arrive as one PR that Renovate merges once every check passes; this is the standing exception to the merge rule above. GitHub Actions updates, Doxygen updates, and major updates wait for a person. Renovate tracks Doxygen from `DOXYGEN_TAG` in `.github/workflows/api-docs.yml`; its pull request changes the release and `DOXYGEN_SHA256` together. Renovate never proposes a Django major or a Python version; those are reviewed manually. Dependabot only opens security fixes, which is a repository setting, and `dependabot-automerge.yml` merges the pip patch/minor ones. `version-watch` checks Python patch releases and Python/Django support dates and the next Django LTS. If a CI check name changes, update the required checks on both `develop` and `master` too. In public repositories, scheduled workflows stop after 60 days without activity; re-enable them from the Actions page.

Shared Page Update checks reversigo's latest release weekly and opens a pull request when the shared page changes. CI starts after a person approves it, and the workflow never merges the pull request. Closing the pull request skips that release; failures are reported in an issue.

The Verify Deploy workflow checks production after pushes to `master` and daily. Render serves `https://reversipython.onrender.com`; `/version` returns `RENDER_GIT_COMMIT` (or `unknown`) so the workflow can confirm the deployed revision. Keep `scripts/verify-deploy.sh` site files in sync with the `render.yaml` Build Filter; `reversi/test/**` and `reversi/tests.py` are excluded.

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
