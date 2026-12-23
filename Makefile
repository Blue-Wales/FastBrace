# Engineering quality and documentation site targets
PYTHON_TARGETS := api application domain entrance event_handlers infrastructure main.py tests scripts/check_layer_style.py
# Include bilingual README files and documentation targets
DOC_TARGETS := $(shell find README.md README.zh-CN.md CONTRIBUTING.md SECURITY.md CODE_OF_CONDUCT.md docs agent-docs -not -path '*/node_modules/*' -name '*.md' -type f 2>/dev/null) $(wildcard 模块开发指南.md 需求迭代.md) skills/SKILL.md $(wildcard skills/references/*.md) .agents/skills/SKILL.md $(wildcard .agents/skills/references/*.md)

# Docs commands load nvm via bash
SHELL := /bin/bash
.SHELLFLAGS := -c

.PHONY: lint lint-fix format typecheck test pre-commit layer-style agent-finish docs-dev docs-build docs-preview

# VitePress documentation helper
define npm_run
	@[ -f $(HOME)/.nvm/nvm.sh ] && . $(HOME)/.nvm/nvm.sh >/dev/null 2>&1 && { nvm use 22 >/dev/null 2>&1 || true; }; cd docs && { command -v npm >/dev/null 2>&1 || { echo "Node.js/npm not found. Please install Node.js (nvm recommended)."; exit 1; }; } && npm run $(1)
endef

docs-dev:
	$(call npm_run,docs:dev)

docs-build:
	$(call npm_run,docs:build)

docs-preview:
	$(call npm_run,docs:preview)

lint:
	uv run ruff check $(PYTHON_TARGETS)
	uv run mypy $(PYTHON_TARGETS)
	uv run python scripts/check_layer_style.py
	uv run mdformat --check $(DOC_TARGETS)

lint-fix:
	uv run ruff check --fix $(PYTHON_TARGETS)
	uv run mdformat $(DOC_TARGETS)

format:
	uv run ruff check --fix $(PYTHON_TARGETS)

typecheck:
	uv run mypy $(PYTHON_TARGETS)

test:
	uv run pytest

layer-style:
	uv run python scripts/check_layer_style.py

pre-commit:
	uv run pre-commit run --all-files

agent-finish: lint-fix lint
