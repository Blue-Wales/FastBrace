# Static Checks & Boundaries

## Tool Responsibilities

| Source                          | Responsibility                                                               |
| ------------------------------- | ---------------------------------------------------------------------------- |
| Ruff config in `pyproject.toml` | Python syntax, imports, baseline style, and common bug patterns              |
| mypy config in `pyproject.toml` | Type checking and module/directory boundaries                                |
| `scripts/check_layer_style.py`  | The FB rules below, AST- and token-based, read-only, without loading the app |
| Makefile / pre-commit           | Combined check execution; `mdformat` checks Markdown, including skill docs   |

`make lint` runs read-only checks, `make lint-fix` fixes auto-fixable Ruff and Markdown issues, and `make format` runs Ruff auto-fixes only. `ruff format` is intentionally not enabled—do not run it, as it would overwrite the project's API statement blank-line convention. `make agent-finish` runs fixes followed by checks; `make layer-style` runs the layered-style checker alone.

## Custom Check Scope

By default, the checker inspects HTTP route functions in `api/*.py` registered on a FastAPI `APIRouter` created in that file, as well as interfaces defined in `domain/repo/interfaces/*.py` and `domain/service/interfaces/*.py`. It supports both default-value and `Annotated` forms of `Depends`, import aliases, and multi-line calls. Helper functions, request models, WebSockets, and dynamically registered routes are outside the route check scope.

| Code  | Automated Check                                                                                                                                                                                                                      |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| FB000 | Target file cannot be parsed                                                                                                                                                                                                         |
| FB001 | All parameters other than `request` and route path parameters `{param}` must be injected via `Depends`; variadic parameters (`*args`/`**kwargs`) are forbidden                                                                       |
| FB002 | Every `return` must use `JSONResponse(status_code=HTTP_200_OK, content=result)` (`/health` and `/health/*` probe contracts are exempt)                                                                                               |
| FB003 | Route functions must have a non-empty docstring                                                                                                                                                                                      |
| FB004 | Route function bodies must not contain comment tokens (`#` inside strings is not treated as a comment)                                                                                                                               |
| FB005 | Exactly one blank line between sibling top-level statements inside a route (including after the docstring); exactly two blank lines between adjacent top-level functions (decorators included); multi-line expressions are not split |
| FB006 | Interface classes and public methods must have a non-empty docstring                                                                                                                                                                 |
| FB010 | `domain/**` must not reverse-import `api`, `application`, `entrance`, or `event_handlers`; pure domain modules (all except `domain/repo/*.py`) must not import `sqlalchemy` or `infrastructure.models`                               |
| FB011 | `application/**` must not import any `api`, `entrance`, or `event_handlers` modules                                                                                                                                                  |
| FB012 | `infrastructure/**` must not reverse-import upper business layers (except the explicit route assembly entrypoint `infrastructure/core/routers.py`)                                                                                   |

The checker does not auto-rename parameters or rewrite return values, avoiding accidental contract changes. Endpoints that require no request payload may accept only dependencies. `FB001` only validates signature shape and cannot prove that `request` types match business requirements; `FB006` only verifies docstring presence and cannot prove contract completeness.

To target a single file, run `uv run python scripts/check_layer_style.py api/role.py`. No hidden legacy exemptions or auto-generated baselines are maintained; pre-existing route violations are reported as well. Before migrating special protocols such as health probes, file downloads, or webhooks, confirm their response contracts; if an exemption is needed, add an explicit rule with rationale and tests rather than forcing them into business JSON responses just to satisfy lint.

## Still Requires Review & Testing

Responsibility boundaries, interface contract semantics, model/SQL parity, ID validation and serialization, Swagger examples, unified response generation, repository transactions, and centralized config/enum management in [modules.md](modules.md) are not yet automatically verified by the FB checker. Do not treat a passing lint run as proof that these requirements are met. Review file/class naming against [project.md](project.md); this checker does not reintroduce previously removed file-header requirements.
