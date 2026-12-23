# FastBrace

<p align="center">
  <img src="assets/FastBrace.png" alt="FastBrace" width="820" />
</p>

<p align="center">
  <em>A headless, DDD-layered FastAPI backend framework for enterprise admin systems — built with AST architectural guardrails for human and AI engineers.</em>
</p>

<p align="center">
  <a href="https://github.com/Blue-Wales/FastBrace/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Blue-Wales/FastBrace/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.109%2B-009688?logo=fastapi&logoColor=white"></a>
  <a href="https://docs.astral.sh/uv/"><img alt="uv" src="https://img.shields.io/badge/uv-ready-111827"></a>
  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p align="center">
  <img alt="Architecture" src="https://img.shields.io/badge/architecture-DDD-2563EB">
  <img alt="API Docs" src="https://img.shields.io/badge/API-OpenAPI%20%7C%20Swagger-85EA2D?logo=swagger&logoColor=111827">
  <img alt="Database" src="https://img.shields.io/badge/database-SQLite%20%7C%20MySQL%20%7C%20PostgreSQL-4479A1">
  <img alt="Container" src="https://img.shields.io/badge/container-Docker-2496ED?logo=docker&logoColor=white">
</p>

<div align="center">

**English** | [简体中文](./README.zh-CN.md)

[Documentation](https://docs.fastbrace.online/en/) · [Quick Start](#quick-start-30-seconds-zero-external-dependencies) · [Frontend Integrations](#frontend-ecosystem-integrations) · [Architecture](#architecture)

</div>

______________________________________________________________________

## Why FastBrace?

Most FastAPI starters either couple you to a single frontend template or leave you with flat routers that turn into spaghetti once RBAC, background jobs, and AI-generated modules grow. **FastBrace** is a pure, headless admin backend built around five engineering principles:

- **Headless Multi-Frontend Design**: Zero coupling to any UI monolith. Plug directly into best-of-breed React (`shadcn-admin`) or Vue 3 (`Vben Admin`, `Pure Admin`, `Arco Design Pro`) admin dashboards.
- **End-to-End Non-Blocking Async**: Async SQLAlchemy 2.0 (`AsyncSession` + `asyncmy`/`aiosqlite`), `redis.asyncio` (with in-memory zero-config fallback), and offloaded bcrypt/uploads keep your API responsive under peak traffic.
- **Enforced 4-Layer DDD Architecture**: Strict separation across `api`, `application`, `domain`, and `infrastructure`, continuously verified by a static AST checker (`scripts/check_layer_style.py`, rules `FB001`–`FB012`).
- **Production RBAC Out of the Box**: Closure-table role hierarchy (`RoleClosure`), module + action permission trees, dynamic frontend route/menu metadata, and zero-relogin multi-role hot switching (`POST /switch-role`).
- **AI-Native Deterministic Coding**: Ships with structured agent instructions ([skills/SKILL.md](./skills/SKILL.md)) and `make agent-finish` so coding agents (Claude Code, Cursor, Codex, Trae) generate consistent, maintainable modules that pass all architectural checks.

## Frontend Ecosystem Integrations

FastBrace exposes clean REST + RBAC permission tree endpoints (`/login`, `/users/me`, `/permissions/user/detailed`, `/switch-role`) that connect directly to popular open-source admin templates:

| Frontend Template                                                         | Stack                                     | Integration Guide                                                                                                   |
| :------------------------------------------------------------------------ | :---------------------------------------- | :------------------------------------------------------------------------------------------------------------------ |
| **[shadcn-admin](https://github.com/satnaing/shadcn-admin)**              | React + TypeScript + Tailwind + shadcn/ui | [Read Guide](./docs/en/practice/shadcn-admin.md) · [Online](https://docs.fastbrace.online/en/practice/shadcn-admin) |
| **[vue-vben-admin](https://github.com/vbenjs/vue-vben-admin)**            | Vue 3 + TypeScript + Ant Design Vue       | [Read Guide](./docs/en/practice/vben-admin.md) · [Online](https://docs.fastbrace.online/en/practice/vben-admin)     |
| **[vue-pure-admin](https://github.com/pure-admin/vue-pure-admin)**        | Vue 3 + TypeScript + Element Plus         | [Read Guide](./docs/en/practice/pure-admin.md) · [Online](https://docs.fastbrace.online/en/practice/pure-admin)     |
| **[Arco Design Pro](https://github.com/arco-design/arco-design-pro-vue)** | Vue 3 + TypeScript + Arco Design          | [Read Guide](./docs/en/practice/arco-admin.md) · [Online](https://docs.fastbrace.online/en/practice/arco-admin)     |

<table width="100%">
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/en/shadcn-admin/02-dashboard-menu.png" alt="shadcn-admin connected to FastBrace" width="100%" />
      <br /><sub><b>shadcn-admin (React)</b> — Dynamic sidebar & role switching</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/en/vben-admin/01-dynamic-menu.png" alt="vue-vben-admin connected to FastBrace" width="100%" />
      <br /><sub><b>vue-vben-admin (Vue 3)</b> — Closure-table RBAC & menu tree</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/en/pure-admin/pure-admin.png" alt="vue-pure-admin connected to FastBrace" width="100%" />
      <br /><sub><b>vue-pure-admin (Vue 3)</b> — User CRUD, avatar upload & button permissions</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/en/arco-admin/arco-admin.png" alt="Arco Design Pro connected to FastBrace" width="100%" />
      <br /><sub><b>Arco Design Pro (Vue 3)</b> — Dynamic route tree & fine-grained permissions</sub>
    </td>
  </tr>
</table>

## Architecture

<p align="center">
  <img src="assets/FastBrace-architecture.jpg" alt="FastBrace DDD Architecture" width="780" />
</p>

```text
FastBrace/
├── api/                 # Presentation layer: FastAPI routers, typed Depends DI, request/response schemas
├── application/         # Application layer: async use-case orchestration & decoupled DTOs
├── domain/              # Domain layer: entities, value objects, domain events, services & async repos
├── infrastructure/      # Infrastructure layer: app factory, IoC, middlewares, ORM models, storage, Redis, Celery
├── entrance/            # Process entrypoints: API server, event bus worker, cron scheduler
├── event_handlers/      # Asynchronous domain event subscribers (e.g. welcome email delivery)
├── scripts/             # AST layer guard (check_layer_style.py), DB & permission initializers
├── skills/              # AI coding agent Skill specification & reference rules
└── deploy/              # Production Dockerfile, Docker Compose stack & helper scripts
```

## Quick Start (30 Seconds, Zero External Dependencies)

`settings.dev.yaml` ships with **SQLite (`aiosqlite`) + in-memory cache + local file storage** out of the box — no MySQL, Redis, or Docker required to try FastBrace on Windows, macOS, or Linux.

### 1. Install Dependencies

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace
uv sync --all-extras
```

### 2. Initialize Database & Permission Tree

```bash
# Creates local SQLite DB, tables, and default super-admin (admin / admin123456)
uv run python scripts/init_database.py

# Seeds module/action permission resources and frontend route metadata
uv run python scripts/permission_init.py
```

### 3. Start the API Server

```bash
uv run python main.py server api
```

Open in your browser:

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Health & Probes: `http://127.0.0.1:8000/health`, `/health/live`, `/health/ready`

### 4. Optional Background Workers & CLI

```bash
# Start cross-domain event bus consumer
uv run python main.py server events

# Start Celery Beat dynamic cron scheduler
uv run python main.py server cron_jobs

# Run Alembic migrations or re-seed admin/permissions via CLI
uv run python main.py db migrate
uv run python main.py db seed
```

## AI-Assisted Development & Quality Gates

FastBrace enforces consistent architecture across human contributors and AI coding agents via Ruff, Mypy, pytest, and the AST layer guard (`scripts/check_layer_style.py`):

```bash
# Run all static checks (Ruff, Mypy, AST layer guard, Markdown lint)
make lint

# Auto-fix formatting and re-verify all checks (recommended after AI edits)
make agent-finish

# Run unit and async integration tests
make test
```

## Documentation & Community

- **Online Docs (English)**: [https://docs.fastbrace.online/en/](https://docs.fastbrace.online/en/)
- **Local Docs Server**: `cd docs && npm install && npm run docs:dev`
- **Discussions & Q&A**: [GitHub Discussions](https://github.com/Blue-Wales/FastBrace/discussions)
- **Bug Reports & Feature Requests**: [GitHub Issues](https://github.com/Blue-Wales/FastBrace/issues)
- **Contributing**: See [CONTRIBUTING.md](./CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md)
- **Security Policy**: See [SECURITY.md](./SECURITY.md)

## License

Released under the [MIT License](./LICENSE).
