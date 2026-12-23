# Why FastBrace

## Background

In the era of AI-assisted engineering, shipping a prototype is faster than ever — yet keeping an enterprise admin backend clean, secure, and maintainable over months of iteration remains difficult. Most FastAPI starter templates either tie you to a single frontend repository or organize routes and ORM queries in flat files that quickly degrade when multiple engineers or AI coding agents add modules.

**FastBrace** was designed as a **headless, DDD-layered FastAPI admin foundation** that solves five practical engineering problems:

1. **Decoupled from any frontend monolith**: Exposes clean auth, RBAC, and dynamic menu endpoints so you can pair it with React (`shadcn-admin`) or Vue 3 (`Vben Admin`, `Pure Admin`, `Arco Design Pro`) without rewriting backend conventions.
1. **Enforced architecture boundaries**: Four-layer DDD (`api`, `application`, `domain`, `infrastructure`) backed by a zero-runtime AST linter (`scripts/check_layer_style.py`, rules `FB001`–`FB012`) that catches contract and cross-layer import violations in CI.
1. **Enterprise RBAC ready on day one**: Closure-table role hierarchy (`RoleClosure`), module + action permission trees, dynamic route metadata, and multi-role hot switching (`POST /switch-role`) without forcing users to log out.
1. **AI-native deterministic workflow**: Built-in agent instructions (`skills/SKILL.md`) paired with `make agent-finish` keep AI-generated modules aligned with the exact same conventions as hand-written code.
1. **Production engineering included**: `uv` toolchain, Ruff, Mypy, pytest, structured Loguru JSON logging, Redis-backed JWT revocation, dual domain event buses, Celery RedBeat cron jobs, and Docker/GitHub Actions pipelines.

## Comparison with `full-stack-fastapi-template`

The official [full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) is an excellent general-purpose full-stack starter. **FastBrace** targets a more specialized use case — production admin backends with complex RBAC and pluggable admin UIs:

<div class="fh-compare">

|        Dimension         | FastBrace                                                                                                        | full-stack-fastapi-template                                                         |
| :----------------------: | :--------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------- |
|  **Frontend Strategy**   | **Headless backend** — verified integration guides for React (`shadcn-admin`) and Vue 3 (`Vben`, `Pure`, `Arco`) | Single tightly coupled React frontend in the same repository                        |
|     **Architecture**     | **4-layer DDD** (`api` / `application` / `domain` / `infrastructure`) + AST guardrails (`FB001`–`FB012`)         | Flat routers, CRUD helpers, and SQLModel schemas                                    |
| **Authorization (RBAC)** | **Closure-table role hierarchy**, module & action permission trees, dynamic menus, multi-role hot switching      | Simple `is_superuser` boolean flag                                                  |
|   **Auth & Security**    | Stateful JWT + Redis token revocation (with graceful fallback) + optional `RSA-OAEP-SHA256` password transport   | Stateless JWT authentication                                                        |
| **Events & Scheduling**  | Dual in-memory & Celery domain event buses + Redis-backed `celery-redbeat` dynamic cron scheduler                | Not built in by default                                                             |
|  **AI Coding Harness**   | **Built-in `skills/SKILL.md`** + AST layer guard + `make agent-finish` verification loop                         | Not built in                                                                        |
|       **Best Fit**       | Enterprise admin panels, multi-role SaaS backends, teams using AI coding agents with custom React/Vue UIs        | Minimal full-stack apps wanting the official FastAPI + React starter out of the box |

</div>

> [!TIP]
> Choose **FastBrace** when you need an enterprise RBAC + DDD backend that connects cleanly to your preferred React or Vue admin dashboard and stays consistent under rapid human + AI iteration. Choose **full-stack-fastapi-template** if you prefer a minimal single-repo React + FastAPI starter without DDD layering.

## Production Highlights in Real Business Scenarios

Beyond clean structure and out-of-the-box RBAC, FastBrace is engineered around the **5 real-world failure modes** that hurt admin backends in production:

| Real-World Scenario                                    | What Goes Wrong in Typical Starters                                                                                            | How FastBrace Solves It (With Numbers)                                                                                                                                                                            |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Morning login spikes & slow report queries**         | A single 100–300ms password hash or 2s report query blocks the event loop; just 10 concurrent users can stall the whole worker | **100% non-blocking request pipeline** across DB, cache, CPU-heavy password hashing, and file uploads — keeping health probes and dashboards responsive under load                                                |
| **Concurrent role edits & bulk updates**               | Shared request sessions risk cross-request rollback leaks and flaky concurrency errors                                         | Every request runs in an isolated async session (**0 cross-request session collisions**), while background cron/Celery jobs use a dedicated isolated channel                                                      |
| **Account suspension, password reset & cache hiccups** | Revoked users keep using old tokens, or a 1–2s Redis blip cascades into site-wide timeouts                                     | **Sub-second token revocation** across all sessions on password change or account disable; automatic graceful fallback to stateless JWT checks during cache blips                                                 |
| **Multi-region teams & strict REST monitoring**        | Hardcoded single-language errors and fixed HTTP 200 envelopes break international DX and HTTP-based alerting                   | Automatic `Accept-Language` switching (`en-US` / `zh-CN`) + **2 response modes** (`envelope_200` for **100% compatibility** with existing frontends, or `semantic_http` for standard `401/403/404/422/500` codes) |
| **Scaling with multiple engineers & AI agents**        | Routes bloat with repetitive wiring code and layers drift into circular imports                                                | Typed `Depends` wiring cuts **60%+ boilerplate per route**, keeps **0 API imports** in business logic, and enforces **12 automated guardrails** in under 1 second                                                 |
