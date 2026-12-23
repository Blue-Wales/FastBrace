# Core Components Design Guide

This document describes the responsibilities of each file in `infrastructure/core/` — the "runtime skeleton" of the infrastructure layer.

## File Responsibilities

| File                   | Responsibility                                                                                           |
| ---------------------- | -------------------------------------------------------------------------------------------------------- |
| `app.py`               | FastAPI application factory: creates the app, preloads modules, assembles middleware and routes          |
| `settings.py`          | Configuration models: loads and validates all configuration from YAML with Pydantic Settings             |
| `container.py`         | IoC container: Bean registration (singleton/prototype) and `get_bean` retrieval                          |
| `routers.py`           | Router registration: mounts `APIRouter` by business domain                                               |
| `error_handler.py`     | Exception system: common exception checks and the global exception handler                               |
| `enum_var.py`          | Core enums: core business-domain enums are defined here for easy import by business domains and globally |
| `log.py`               | Log manager: per-module logging configuration based on Loguru                                            |
| `middlewares.py`       | Middleware: request logging, JWT authentication                                                          |
| `permissions_limit.py` | Permission dependencies                                                                                  |

## Startup Assembly Order (app.py)

`create_app(app_settings)` completes application initialization:

1. Initialize logging (`init_logger`);
1. **Preload modules** (`auto_load_modules`)
1. Initialize the database engine and sessions (`init_database`) and the Redis connection pool (`init_cache`);
1. Assemble exception handlers, middleware, and routes, and install the OpenAPI examples.

## Dependency Injection (container.py)

`Container` supports two scopes:

- `SINGLETON`: one shared instance globally;
- `PROTOTYPE`: a new instance per `get_bean` call (used to inject request-scoped `db` sessions).

Global container instances: `application_factory` / `domain_service_factory` / `repository_factory`, each managing the Beans of its own layer.

## Exception System (error_handler.py)

All business exceptions inherit from `FastBraceException`; `global_exception_handler` converts them uniformly into a standard JSON response:

```text
NotFoundError(404) / PermissionDeniedError(403) / InvalidInputError(422)
        │
FastBraceException (status_code)
        │
build_error_response → {"code": ..., "error": "localized title", "error_message": ...}
```

Business code simply raises domain exceptions without repetitive `try/except` blocks in routes:

- **Automatic bilingual messages**: Switches between professional English (`en-US`) and Chinese (`zh-CN`) error titles based on the `Accept-Language` header.
- **Two configurable response modes** via `api.http_status_mode`:
  - `envelope_200` (default): returns HTTP 200 envelopes for **100% compatibility** with existing admin frontend interceptors;
  - `semantic_http`: returns standard HTTP status codes (`401/403/404/409/422/500`) for REST clients and HTTP-based alerting.

## Middleware (middlewares.py)

- `RequestLogMiddleWare`: records request latency and injects a request-scoped `request_id` into every structured log entry for fast troubleshooting;
- `JWTAuthMiddleware`: verifies JWT tokens and Redis revocation state asynchronously (`_should_exclude_path` allows `/docs`, `/login`, `/health`, etc.), with automatic graceful fallback to stateless JWT checks if Redis experiences transient network blips.
