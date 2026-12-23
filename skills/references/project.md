## Project rules

当前项目是 **FastBrace**，采用 **DDD (领域驱动设计) + 分层架构**，基于 **FastAPI + SQLAlchemy + MySQL** 构建

### 技术栈

FastAPI、SQLAlchemy 2.0（`AsyncSession` + `asyncmy` / `aiosqlite`）、MySQL / SQLite / PostgreSQL、Redis（`redis.asyncio`）、Celery、Pydantic Settings 和 Loguru。
依赖范围以 `pyproject.toml` 为准，锁定版本以 `uv.lock` 为准，本文不维护版本副本。

### 项目目录结构

```
FastBrace/
├── api/                          # API接口层 (Presentation Layer)
│   ├── dependencies.py           # 类型化 FastAPI Depends 依赖装配器
│   ├── dto/                      # 数据传输对象
│   ├── request_body/             # 请求体模型
│   ├── response_body/            # 响应体模型（统一重导出 application/dto/）
│   ├── response_model/           # 响应模型 (用于Swagger文档)
│   ├── third_party_body/         # 第三方接口模型
│   └── *.py                      # 路由模块文件
├── application/                  # 应用服务层 (Application Layer)
│   ├── dto/                      # 应用层共享响应与 DTO 模型（不反向依赖 api/）
│   ├── tasks/                    # Celery定时任务
│   └── *_app.py                  # 异步应用服务类
├── domain/                       # 领域层 (Domain Layer)
│   ├── aggregate_root/           # 聚合根
│   ├── entity/                   # 领域实体（纯净无 ORM 依赖）
│   ├── events/                   # 领域事件
│   ├── repo/                     # 异步 SQLAlchemy 2.0 仓储实现
│   │   └── interfaces/          # 仓储接口契约（纯净无 ORM 依赖）
│   ├── service/                  # 领域服务实现（纯净无 ORM 依赖）
│   │   └── interfaces/          # 领域服务接口契约
│   └── value_object/             # 值对象
├── infrastructure/               # 基础设施层 (Infrastructure Layer)
│   ├── config/                   # 配置文件
│   ├── core/                     # 核心组件
│   │   ├── app.py               # FastAPI应用创建与异步 lifespan
│   │   ├── routers.py           # 路由注册
│   │   ├── settings.py          # 配置模型（含 api.http_status_mode 与 default_locale）
│   │   ├── container.py         # Bean 依赖注入容器
│   │   ├── middlewares.py       # 异步中间件（JWT/日志/CORS/GZip）
│   │   ├── error_handler.py     # 中英双语异常目录与状态码模式处理
│   │   ├── permissions_limit.py # 权限控制
│   │   └── enum_var.py          # 枚举常量
│   ├── cron/                     # 定时任务配置
│   ├── events/                   # 事件总线
│   ├── migrations/               # 数据库迁移
│   ├── models/                   # 数据库模型 (SQLAlchemy)
│   └── utils/                    # 工具类
├── docs/                         # 文档目录
├── db/                           # 建表SQL文件
├── event_handlers/               # 事件处理器
├── tests/                        # 测试目录
├── README.md                     # 英文开源说明（默认）
├── README.zh-CN.md               # 中文开源说明
├── pyproject.toml                # 依赖、构建、lint和测试配置
└── Makefile                      # 工程质量脚本入口
```

### 代码规范

#### 文件命名规范

| 类型         | 命名规则                    | 示例                         |
| ------------ | --------------------------- | ---------------------------- |
| API路由      | `{模块名}.py`               | `apartment.py`               |
| 应用服务     | `{模块名}_app.py`           | `apartment_app.py`           |
| 领域实体     | `{模块名}.py`               | `apartment.py`               |
| 领域服务实现 | `{模块名}_service.py`       | `apartment_service.py`       |
| 领域服务接口 | `interfaces/{模块名}.py`    | `interfaces/apartment.py`    |
| 仓储实现     | `{模块名}_repo.py`          | `apartment_repo.py`          |
| 仓储接口     | `interfaces/{模块名}.py`    | `interfaces/apartment.py`    |
| 数据模型     | `{模块名}.py`               | `apartment.py`               |
| SQL文件      | `create_{模块名}_table.sql` | `create_apartment_table.sql` |
| 请求体       | `{模块名}_request.py`       | `apartment_request.py`       |
| 响应体       | `{模块名}_response.py`      | `apartment_response.py`      |
| 响应模型     | `{模块名}_res_model.py`     | `apartment_res_model.py`     |
| DTO          | 统一放在 `dto/{模块名}.py`  | `dto/apartment.py`           |
| 值对象       | `{模块名}_vo.py`            | `apartment_vo.py`            |

#### 类命名规范

| 类型     | 命名规则                   | 示例                          |
| -------- | -------------------------- | ----------------------------- |
| 实体     | `{Name}Entity`             | `ApartmentEntity`             |
| 应用服务 | `{Name}ApplicationService` | `ApartmentApplicationService` |
| 领域服务 | `{Name}DomainService`      | `ApartmentDomainService`      |
| 仓储     | `{Name}Repository`         | `ApartmentRepository`         |
| 值对象   | `{Name}VO`                 | `ApartmentSummaryVO`          |
| DTO      | `{Name}DTO`                | `ApartmentListDTO`            |
| 请求体   | `{Action}{Name}Request`    | `CreateApartmentRequest`      |
| 响应体   | `{Name}{Info}Response`     | `ApartmentItemResponse`       |
