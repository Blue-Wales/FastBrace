## Project Rules

This project is **FastBrace**, built with **DDD (Domain-Driven Design) + Layered Architecture** on **FastAPI + SQLAlchemy + MySQL**.

### Tech Stack

FastAPI, SQLAlchemy 2.0 (`AsyncSession` + `asyncmy` / `aiosqlite`), MySQL / SQLite / PostgreSQL, Redis (`redis.asyncio`), Celery, Pydantic Settings, and Loguru.
Dependency version ranges are governed by `pyproject.toml`, and locked versions by `uv.lock`; this document does not maintain duplicate version numbers.

### Project Directory Structure

```
FastBrace/
├── api/                          # API Presentation Layer
│   ├── dependencies.py           # Typed FastAPI Depends dependency providers
│   ├── request_body/             # Request body schemas
│   ├── response_body/            # Response body schemas (re-exported from application/dto/)
│   ├── response_model/           # Response envelope models (for Swagger docs)
│   ├── third_party_body/         # Third-party integration schemas
│   └── *.py                      # Route modules
├── application/                  # Application Service Layer
│   ├── dto/                      # Shared application response & DTO models (no reverse dependency on api/)
│   ├── tasks/                    # Celery scheduled tasks
│   └── *_app.py                  # Async application service classes
├── domain/                       # Domain Layer
│   ├── aggregate_root/           # Aggregate roots
│   ├── entity/                   # Domain entities (pure, no ORM dependency)
│   ├── events/                   # Domain events
│   ├── repo/                     # Async SQLAlchemy 2.0 repository implementations
│   │   └── interfaces/          # Repository interface contracts (pure, no ORM dependency)
│   ├── service/                  # Domain service implementations (pure, no ORM dependency)
│   │   └── interfaces/          # Domain service interface contracts
│   └── value_object/             # Value objects
├── infrastructure/               # Infrastructure Layer
│   ├── config/                   # Configuration files
│   ├── core/                     # Core components
│   │   ├── app.py               # FastAPI app factory and async lifespan
│   │   ├── routers.py           # Route registration
│   │   ├── settings.py          # Settings models (including api.http_status_mode and default_locale)
│   │   ├── container.py         # Bean dependency injection container
│   │   ├── middlewares.py       # Async middlewares (JWT/logging/CORS/GZip)
│   │   ├── error_handler.py     # Bilingual error catalog and HTTP status mode handling
│   │   ├── permissions_limit.py # Permission control
│   │   └── enum_var.py          # Enum constants
│   ├── cron/                     # Cron job configuration
│   ├── events/                   # Event bus
│   ├── migrations/               # Database migrations
│   ├── models/                   # Database ORM models (SQLAlchemy)
│   └── utils/                    # Utility modules
├── docs/                         # Documentation site
├── db/                           # Table creation SQL files
├── event_handlers/               # Event handlers
├── tests/                        # Test suite
├── README.md                     # English README (default)
├── README.zh-CN.md               # Chinese README
├── pyproject.toml                # Dependencies, build, lint, and test configuration
└── Makefile                      # Engineering quality script entrypoints
```

### Code Conventions

#### File Naming Conventions

| Type                      | Naming Pattern                | Example                        |
| ------------------------- | ----------------------------- | ------------------------------ |
| API route                 | `{module}.py`                 | `apartment.py`                 |
| Application service       | `{module}_app.py`             | `apartment_app.py`             |
| Domain entity             | `{module}.py`                 | `apartment.py`                 |
| Domain service impl       | `{module}_service.py`         | `apartment_service.py`         |
| Domain service interface  | `interfaces/{module}.py`      | `interfaces/apartment.py`      |
| Repository implementation | `{module}_repo.py`            | `apartment_repo.py`            |
| Repository interface      | `interfaces/{module}.py`      | `interfaces/apartment.py`      |
| ORM model                 | `{module}.py`                 | `apartment.py`                 |
| SQL schema file           | `create_{module}_table.sql`   | `create_apartment_table.sql`   |
| Request body              | `{module}_request.py`         | `apartment_request.py`         |
| Response body             | `{module}_response.py`        | `apartment_response.py`        |
| Response model            | `{module}_res_model.py`       | `apartment_res_model.py`       |
| DTO                       | `application/dto/{module}.py` | `application/dto/apartment.py` |
| Value object              | `{module}_vo.py`              | `apartment_vo.py`              |

#### Class Naming Conventions

| Type                | Naming Pattern             | Example                       |
| ------------------- | -------------------------- | ----------------------------- |
| Entity              | `{Name}Entity`             | `ApartmentEntity`             |
| Application service | `{Name}ApplicationService` | `ApartmentApplicationService` |
| Domain service      | `{Name}DomainService`      | `ApartmentDomainService`      |
| Repository          | `{Name}Repository`         | `ApartmentRepository`         |
| Value object        | `{Name}VO`                 | `ApartmentSummaryVO`          |
| DTO                 | `{Name}DTO`                | `ApartmentListDTO`            |
| Request body        | `{Action}{Name}Request`    | `CreateApartmentRequest`      |
| Response body       | `{Name}{Info}Response`     | `ApartmentItemResponse`       |
