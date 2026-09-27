.PHONY: help install frontmatter links repo-refs constraints constraints-check require-env freshness lint format format-check check test-ci

PYTHON ?= python3

help:
	@echo "Available commands:"
	@echo "  make install      — Install deps: PyYAML (validators) + npm (Prettier, markdownlint)"
	@echo "  make frontmatter  — Validate YAML frontmatter (ADR-006)"
	@echo "  make links        — Validate repo-relative Markdown links (ADR-006)"
	@echo "  make repo-refs    — Validate env-anchored cross-repo references (ADR-024)"
	@echo "  make constraints   — Regenerate the always-loaded methodology constraints digest (ADR-027)"
	@echo "  make test-ci      — Behavioural tests for the _ci validators (single-file mode)"
	@echo "  make require-env  — Assert AVILA_REPOS_ROOT is set (consumption-time gate, ADR-024)"
	@echo "  make freshness    — Flag docs >90 days since last_updated (ADR-016)"
	@echo "  make lint         — Mechanical Markdown style (markdownlint, BLOCKING)"
	@echo "  make format       — Auto-format Markdown with Prettier"
	@echo "  make format-check — Check Markdown is Prettier-formatted"
	@echo "  make check        — frontmatter + links + repo-refs + constraints-check + format-check + lint (the blocking gates)"

install:
	$(PYTHON) -m pip install pyyaml
	npm install

frontmatter:
	$(PYTHON) _ci/validate_frontmatter.py

links:
	$(PYTHON) _ci/check_links.py

repo-refs:
	$(PYTHON) _ci/validate_repo_refs.py

constraints:
	$(PYTHON) _ci/gen_constraints.py

constraints-check:
	$(PYTHON) _ci/gen_constraints.py --check

require-env:
	@if [ -z "$$AVILA_REPOS_ROOT" ]; then \
	  echo "✖ AVILA_REPOS_ROOT is not set — define it so the env-anchored repo references resolve (see dotenvs/local/example.env / methodology/ADR-024)"; \
	  exit 1; \
	fi
	@echo "✓ AVILA_REPOS_ROOT=$$AVILA_REPOS_ROOT"

freshness:
	$(PYTHON) _ci/flag_stale_docs.py

lint:
	npm run lint

format:
	npm run format

format-check:
	npm run format:check

check: frontmatter links repo-refs constraints-check format-check lint

test-ci:
	./_ci/test-single-file.sh
	./_ci/test-edit-hook.sh
