# Engineering Tooling

## Toolchain

| Tool              | Role                                                                       | Configuration                  |
| ----------------- | -------------------------------------------------------------------------- | ------------------------------ |
| uv                | Dependency and virtual environment management                              | `pyproject.toml` / `uv.lock`   |
| Ruff              | Python static checks and import sorting                                    | `pyproject.toml`               |
| mypy              | Python static type checking                                                | `pyproject.toml`               |
| Layer-style guard | AST route contracts (`FB001`–`FB006`) & DDD import guard (`FB010`–`FB012`) | `scripts/check_layer_style.py` |
| pytest            | Unit tests, convention assertions, and async API tests                     | `pyproject.toml`               |
| pytest-asyncio    | Async test runner support                                                  | `pyproject.toml`               |
| httpx             | ASGI / HTTP API test client                                                | `pyproject.toml`               |
| mdformat          | Markdown documentation format validation                                   | `pyproject.toml`               |
| Makefile          | One-stop command entry (lint, test, layer-style, docs)                     | `Makefile`                     |
| Docker/Compose    | Containerized production deployment                                        | `deploy/`                      |
| GitHub Actions    | Automated CI quality gate & production CD pipeline                         | `.github/workflows/`           |

## One-Command Workflows

```bash
# Install dev dependencies
uv sync --all-extras

# Run Ruff, Mypy, AST layer guard, and Markdown checks
make lint

# Auto-fix Ruff & Markdown formatting issues
make lint-fix

# Auto-fix and re-verify all checks (recommended after AI edits)
make agent-finish

# Run Ruff auto-fixes only
make format

# Run Mypy type checks only
make typecheck

# Run AST route & DDD cross-layer import checks only
make layer-style

# Run the test suite
make test

# Install and run pre-commit hooks
uv run pre-commit install
make pre-commit
```

`make lint-fix` automatically runs Ruff fixes and Markdown formatting. Architectural and type rules that cannot be auto-fixed (such as `FB001`–`FB012` or Mypy errors) are reported with exact file and line numbers for manual adjustment.
