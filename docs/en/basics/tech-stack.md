# Tech Stack

FastBrace's technology choices revolve around three goals: **staying fast under concurrent load**, **clean engineering**, and **AI-friendly consistency**. This page summarizes the core components and why each one matters in production.

## Runtime Environment

| Component | Version Requirement                        | Description                                                                                        |
| --------- | ------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| Python    | 3.10+                                      | Modern type annotations and end-to-end async execution                                             |
| Database  | MySQL 8.x (SQLite / PostgreSQL compatible) | Primary data storage (`utf8mb4` by default) with dialect-portable ORM models                       |
| Redis     | 6+                                         | Async cache, sub-second token revocation, and Celery broker (with graceful fallback)               |
| uv        | Latest stable                              | All-in-one Python, virtualenv, and dependency manager — orders of magnitude faster than pip/poetry |

## Core Dependencies

| Category         | Component                     | Version       | Purpose & Production Benefit                                                                                      |
| ---------------- | ----------------------------- | ------------- | ----------------------------------------------------------------------------------------------------------------- |
| Web framework    | FastAPI                       | 0.109+        | High-performance async API framework with OpenAPI/Swagger and typed `Depends` injection                           |
| ASGI server      | Uvicorn                       | 0.27+         | Production-grade ASGI server launched in one command via `main.py`                                                |
| ORM              | SQLAlchemy                    | 2.0+          | Request-isolated `AsyncSession` (zero cross-request session collisions) plus a dedicated sync channel for workers |
| Database drivers | asyncmy / aiosqlite / PyMySQL | Latest stable | Non-blocking async drivers for live API traffic; sync drivers for Celery workers and migrations                   |
| Migrations       | Alembic                       | 1.13+         | Versioned schema migrations                                                                                       |
| Configuration    | Pydantic Settings             | 2.0+          | Type-safe YAML + environment overrides, including response mode and locale switches                               |
| Validation       | Pydantic                      | 2.0+          | Request, response, and decoupled DTO validation and serialization                                                 |
| Auth & Security  | PyJWT / bcrypt / anyio        | 2.10+ / 4.3+  | JWT verification with CPU-heavy password hashing offloaded to worker threads                                      |
| Cache            | Redis (`redis.asyncio`)       | 5.0+          | Async connection pool for instant token revocation and version checks                                             |
| Task queue       | Celery                        | 5.3+          | Background jobs and cross-domain event handling isolated from live HTTP traffic                                   |
| Scheduler        | Celery Redbeat                | 2.3+          | Redis-backed distributed periodic task scheduler                                                                  |
| Logging          | Loguru                        | 0.7+          | Structured logging with request-scoped `request_id` tracing                                                       |
| Encryption       | cryptography                  | 42.0+         | Optional `RSA-OAEP-SHA256` encrypted password transport                                                           |
| Object storage   | oss2                          | 2.18+         | Alibaba Cloud OSS uploads offloaded to worker threads (optional)                                                  |
| Templates        | Jinja2                        | 3.1+          | Email and notification template rendering                                                                         |

> For the exact version constraints, see `dependencies` in `pyproject.toml` at the repository root. Install all dependencies with `uv sync --all-extras`.

## Next Steps

- Responsibilities of each directory: [Directory Structure](./project-structure)
- Layered design and coding conventions: [Architecture Guide](/en/advanced/architecture/domain-layer)
