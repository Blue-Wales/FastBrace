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
  <img alt="Database" src="https://img.shields.io/badge/database-MySQL-4479A1?logo=mysql&logoColor=white">
  <img alt="Container" src="https://img.shields.io/badge/container-Docker-2496ED?logo=docker&logoColor=white">
</p>

<div align="center">

[简体中文](./README.md) | **English**

[Documentation](https://docs.fastbrace.online/en/) · [Quick Start](#quick-start) · [Architecture](#architecture) · [Frontend Integrations](#frontend-ecosystem-integrations)

</div>

______________________________________________________________________

## Why FastBrace?

Most FastAPI starters either couple you to a single frontend template or leave you with flat routers that turn into spaghetti once RBAC, background jobs, and AI-generated modules grow. **FastBrace** is a pure, headless admin backend built around four engineering principles:

- **Headless Multi-Frontend Design**: Zero coupling to any UI monolith. Plug directly into best-of-breed React (`shadcn-admin`) or Vue 3 (`Vben Admin`, `Pure Admin`, `Arco Design Pro`) admin dashboards.
- **Enforced 4-Layer DDD Architecture**: Strict separation across `api`, `application`, `domain`, and `infrastructure`, continuously verified by a static AST checker (`scripts/check_layer_style.py`, rules `FB001`–`FB012`) that catches route contract and cross-layer import violations without importing app runtime.
- **Production RBAC Out of the Box**: Closure-table role hierarchy (`RoleClosure`), module + action permission trees, dynamic frontend route/menu metadata, and zero-relogin multi-role hot switching (`POST /switch-role`).
- **Stateful Auth, Events & Dynamic Cron**: JWT access/refresh tokens with Redis revocation (and automatic stateless fallback if Redis is unreachable), optional `RSA-OAEP-SHA256` password transport encryption, dual in-memory/Celery domain event buses, and Redis-backed `celery-redbeat` scheduled jobs.
- **AI-Native Deterministic Coding**: Ships with structured agent instructions ([skills/SKILL.md](./skills/SKILL.md)) and `make agent-finish` so coding agents (Claude Code, Cursor, Codex, Trae) generate consistent, maintainable modules that pass all architectural checks.

## Architecture

<p align="center">
  <img src="assets/FastBrace-architecture.png" alt="FastBrace DDD Architecture" width="780" />
</p>

```text
FastBrace/
├── api/                 # Presentation layer: FastAPI routers, request/response schemas, DTOs
├── application/         # Application layer: use-case orchestration & transaction boundaries
├── domain/              # Domain layer: entities, value objects, domain events, services & repo interfaces
├── infrastructure/      # Infrastructure layer: app factory, IoC, middlewares, ORM models, Redis, Celery
├── entrance/            # Process entrypoints: API server, event bus worker, cron scheduler
├── event_handlers/      # Asynchronous domain event subscribers (e.g. welcome email delivery)
├── scripts/             # AST layer guard (check_layer_style.py), DB & permission initializers
├── skills/              # AI coding agent Skill specification & reference rules
└── deploy/              # Production Dockerfile, Docker Compose stack & helper scripts
```

## Frontend Ecosystem Integrations

FastBrace exposes clean REST + RBAC permission tree endpoints (`/login`, `/users/me`, `/permissions/user/detailed`, `/switch-role`) that connect directly to popular open-source admin templates:

| Frontend Template                                                         | Stack                                     | Integration Guide                                                                                                   |
| :------------------------------------------------------------------------ | :---------------------------------------- | :------------------------------------------------------------------------------------------------------------------ |
| **[shadcn-admin](https://github.com/satnaing/shadcn-admin)**              | React + TypeScript + Tailwind + shadcn/ui | [Read Guide](./docs/en/practice/shadcn-admin.md) · [Online](https://docs.fastbrace.online/en/practice/shadcn-admin) |
| **[vue-vben-admin](https://github.com/vbenjs/vue-vben-admin)**            | Vue 3 + TypeScript + Ant Design Vue       | [Read Guide](./docs/en/practice/vben-admin.md) · [Online](https://docs.fastbrace.online/en/practice/vben-admin)     |
| **[vue-pure-admin](https://github.com/pure-admin/vue-pure-admin)**        | Vue 3 + TypeScript + Element Plus         | [Read Guide](./docs/en/practice/pure-admin.md) · [Online](https://docs.fastbrace.online/en/practice/pure-admin)     |
| **[Arco Design Pro](https://github.com/arco-design/arco-design-pro-vue)** | Vue 3 + TypeScript + Arco Design          | [Read Guide](./docs/en/practice/arco-admin.md) · [Online](https://docs.fastbrace.online/en/practice/arco-admin)     |

<table>
  <tr>
    <td align="center">
      <img src="docs/assets/shadcn-admin/02-dashboard-menu.png" alt="shadcn-admin connected to FastBrace" width="420" />
      <br /><sub><b>shadcn-admin (React)</b> — Dynamic sidebar & role switching</sub>
    </td>
    <td align="center">
      <img src="docs/assets/vben-admin/01-dynamic-menu.png" alt="vue-vben-admin connected to FastBrace" width="420" />
      <br /><sub><b>vue-vben-admin (Vue 3)</b> — Closure-table RBAC & menu tree</sub>
    </td>
  </tr>
</table>

## Quick Start

### 1. Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/)
- MySQL 8.x & Redis 6+ (or launch both in 10 seconds with Docker):

```bash
docker run -d --name fastbrace-mysql -p 3306:3306 -e MYSQL_ROOT_PASSWORD=PASSWORD mysql:8.0
docker run -d --name fastbrace-redis -p 6379:6379 redis:7
```

### 2. Install Dependencies

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace
uv sync --all-extras
```

### 3. Initialize Database & Permission Tree

```bash
# Creates database, tables, and default super-admin (admin / admin123456)
uv run python scripts/init_database.py

# Seeds module/action permission resources and frontend route metadata
uv run python scripts/permission_init.py
```

### 4. Start the API Server

```bash
uv run python main.py server api
```

Open in your browser:

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Health & Probes: `http://127.0.0.1:8000/health`, `/health/live`, `/health/ready`

### 5. Optional Background Workers & CLI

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

# Run unit tests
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
