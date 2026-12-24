# Business Module Contracts

This document is the single source of truth for layered business rules. See [project.md](project.md) for directory, file, and class naming, and [lint.md](lint.md) for automated checks and formatting rules.

## Implementation Order

Confirm the business models and API contracts first, then implement ORM models and table creation SQL, necessary entities/value objects, repository interfaces and implementations, necessary domain services, application orchestration, request/response models and API routes, and finally register routes and verify. For existing modules, make incremental adjustments across affected layers only.

## Data Models, SQL, Entities & Value Objects

- Define entities, value objects, and persistence models according to business documents and data models; do not invent business fields from examples.
- Whenever `infrastructure/models/{module}.py` is created or modified, immediately synchronize the complete final schema in `db/create_{module}_table.sql`. Columns, types, defaults, nullability, column/table comments, primary keys, unique constraints, and indexes must match.
- Use `CREATE TABLE IF NOT EXISTS` in SQL; MySQL tables must use `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`. Initialization SQL does not replace migrations for existing tables; evaluate migration needs separately and never use `CREATE TABLE` scripts to alter existing tables.
- When handling files or media resources, read [file-resource.md](file-resource.md); unified upload and association rules are maintained solely in that document.

## API Routes

- Name business request parameters `request`; variants such as `request_data` or `data` are forbidden. Consolidate request fields into request models; use request model dependencies for query parameters, and declare path parameters directly in the function signature matching the route template `{param}` while preserving existing HTTP contracts.
- Inject all parameters other than `request` and path parameters via `Depends`. Prefer declaring typed `Depends` providers in `api/dependencies.py` (which still delegate to `application_factory` / `domain_service_factory` / `repository_factory` under the hood) rather than repeating string-based `get_bean(...)` calls in every route body. Place shared utility dependencies in `infrastructure/utils/`, and never perform authentication, parameter transformation, or database operations directly in routes.
- Route function bodies should contain only a concise pure English docstring, calls to injected application/service methods to obtain `result`, and the unified return statement. File uploads and queries must go through the file application service.
- Always return `return JSONResponse(status_code=HTTP_200_OK, content=result)`. Business exceptions are handled uniformly by `infrastructure/core/error_handler.py` based on `Accept-Language` and `api.http_status_mode` (default `envelope_200`, optional `semantic_http`); do not swallow framework authentication or request validation HTTP status codes.
- Do not write inline comments inside route functions. Blank-line rules between statements and functions are enforced by the lint docs and checker script, and are not duplicated here.
- Register routes in `infrastructure/core/routers.py` and declare request, response, and Swagger models. If special protocols (such as health probes or streaming downloads) conflict with the unified JSON contract, document the boundary explicitly and design them separately rather than automatically converting them to HTTP 200 JSON.

## Requests, Responses & DTOs

- Define `api/request_body/` and `api/response_body/` according to business documents; outer Swagger response models in `api/response_model/` must match actual output.
- Shared response/DTO models used by `application/` must live in `application/dto/`, with `api/response_body/` re-exporting them as needed, ensuring `application/` never reverse-imports `api/` (enforced by `FB011`).
- Place validation and type conversion inside schema models. Represent large integer IDs as decimal strings in HTTP requests and responses, converting to domain types internally; when accepting integer inputs for compatibility, validate ranges explicitly and reject booleans, floats, and invalid strings without silent truncation. Precision already lost on the frontend cannot be recovered by the backend.
- Provide non-empty, type-accurate `Field(..., examples=[...])` for fields. A single complete example for a list field is `examples=[[2025, 2024]]`; scalar fields use `examples=[2025]`. Document enum values and meanings based on `infrastructure/core/enum_var.py`, using the same enum definitions for both examples and validation.
- Shape DTOs to trim or enrich fields per endpoint and compose cross-domain data; never expose ORM objects or internal sensitive fields directly.

## Repository Interfaces & Implementations

- Repositories provide single-domain CRUD, query, and batch persistence capabilities needed by application and domain services; they do not contain cross-domain decisions or business orchestration. Keep them in `domain/repo/` (with interfaces in `domain/repo/interfaces/`).
- Interface classes must document overall responsibilities and shared constraints; public methods must clearly describe business intent, parameters, return values, and domain exceptions (explicitly noting when none are raised). Add notes for pagination, sorting, idempotency, null handling, or transaction semantics where relevant. Interfaces must not expose ORM, Session, SQL, or table schema details.
- Keep signatures, type annotations, implementations, callers, and tests consistent. Implementation docstrings should only supplement persistence strategies, query algorithms, database compatibility, or performance notes rather than duplicating interface contracts.
- Implementations must use async SQLAlchemy 2.0 (`AsyncSession`) with `await self.db.execute(select(...))`, `update(...)`, `delete(...)`, `insert(...)`, and `await self.flush()`. Do not fall back to synchronous `self.db.query(...)` or `scoped_session` on async request paths. For bulk inserts, use `await self.db.execute(insert(Model), data_list)` or `await self.batch_upsert(...)`.
- Offload CPU-bound operations (such as `bcrypt` password hashing/verification) and synchronous external SDK I/O (such as synchronous object storage uploads) to worker threads via `anyio.to_thread.run_sync` so the event loop is never blocked; use `redis.asyncio` for all Redis operations.
- Transaction commits and rollbacks are managed centrally by the request-scoped async `get_db()`, while Celery workers and maintenance scripts use independent synchronous `celery_db()` / `init_sync_database()`. For multi-repository atomicity, combine `await self.flush()` or nested savepoints as needed.

## Application Services

- Orchestrate repositories, domain services, requests, and responses; enforce single-domain business rules; and publish async events or notifications when needed.
- Generate unified responses via `generate_response` on both success and error branches, then return `model_dump()`; never hand-assemble status codes or error dictionaries.
- Never call `db.commit()`, `db.rollback()`, or execute raw SQL directly.

## Domain Services

- Use domain services for third-party API integrations, cross-domain collaboration, or complex domain algorithms worth encapsulating independently. Simple single-domain logic belongs in application services; do not create unnecessary domain services.
- Interface classes must describe responsibilities and collaboration boundaries (explicitly listing involved domains for cross-domain services); public methods must specify inputs, outputs, failure semantics, and special constraints.
- Implementations should only add rule composition, algorithm details, or external protocol strategies without repeating interface docs, and must never assemble HTTP responses or access the DI container.

## Configuration & Enums

- Maintain configurable settings in `infrastructure/config/` and load them via settings models in `infrastructure/core/settings.py`. Read third-party URLs and call parameters from configuration instead of hardcoding them in business code; manage credentials through existing environment variable/secret mechanisms and never commit them to the repository.
- Define all enums centrally in `infrastructure/core/enum_var.py`; do not duplicate enum definitions in business modules.
