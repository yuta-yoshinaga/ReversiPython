.PHONY: test test-harness test-e2e lint coverage hooks-test
PYTHON ?= python3

test:
	$(PYTHON) scripts/run_tests.py

test-harness:
	$(PYTHON) -m unittest scripts/test_run_tests.py scripts/test_check_versions.py scripts/test_version_issue.py scripts/test_shared_page.py scripts/test_shared_page_update.py scripts/test_check_api_docs.py

test-e2e:
	$(PYTHON) -m unittest discover -s e2e -v

lint:
	ruff check .

coverage:
	PYTHON=$(PYTHON) bash .claude/skills/coverage-gate/scripts/coverage-gate.sh

hooks-test:
	@set -e; count=0; for t in .claude/hooks/*.test.sh; do [ -f "$$t" ] || continue; count=$$((count + 1)); bash "$$t"; done; [ "$$count" -gt 0 ]
