# 业务模块契约

本文是分层业务规则的唯一来源。目录、文件及类命名查阅 [project.md](project.md)，机械检查与格式规则查阅 [lint.md](lint.md)。

## 实现次序

先确认业务模型及接口契约，再实现模型与建表 SQL、必要的实体/值对象、仓储接口与实现、必要的领域服务、应用编排、请求响应模型与 API，最后注册路由并验证。已有模块按受影响的层增量调整。

## 数据模型、SQL、实体与值对象

- 根据业务文档和数据模型定义实体、值对象及持久化模型；不凭示例补造业务字段。
- 完成或修改 `infrastructure/models/{module}.py` 后，立即同步 `db/create_{module}_table.sql` 的完整最终表结构。字段、类型、默认值、可空性、字段/表注释、主键、唯一约束和索引必须一致。
- SQL 使用 `CREATE TABLE IF NOT EXISTS`，MySQL 表使用 `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`。初始化 SQL 不替代存量表迁移；另行判断迁移需求，不将建表语句当作更新已有表的手段。
- 涉及资源时读取 [file-resource.md](file-resource.md)，统一上传及关联规则只在该文档维护。

## API 路由

- 业务请求参数统一命名 `request`，禁止使用 `request_data`、`data` 等变体。请求字段集中到请求模型；查询参数使用请求模型依赖，路径参数可直接在签名中声明并与路由模板 `{param}` 同名，保留原有 HTTP 契约。
- 除 `request` 与路径参数外的参数一律通过 `Depends` 注入。优先在 `api/dependencies.py` 中声明类型化 `Depends` 装配器（底层仍复用 `application_factory` / `domain_service_factory` / `repository_factory`），避免在每个路由函数体中重复手写字符串 `get_bean(...)`；通用工具依赖放在 `infrastructure/utils/`，不要在路由内实现鉴权、参数转换或数据库操作。
- 函数体只保留简短纯英文 docstring、调用已注入的 application/service 取得 `result` 及统一返回；文件上传/查询走文件应用服务。
- 返回固定为 `return JSONResponse(status_code=HTTP_200_OK, content=result)`。业务异常统一由 `infrastructure/core/error_handler.py` 根据 `Accept-Language` 与 `api.http_status_mode`（默认 `envelope_200`，可选 `semantic_http`）输出；不要借此吞掉框架鉴权、参数校验的 HTTP 状态。
- 路由函数不写行内注释。语句间和函数间的空行规则由 lint 文档及脚本维护，不在这里重复格式模板。
- 在 `infrastructure/core/routers.py` 注册路由并声明请求、响应及 Swagger 模型。健康探针、流式下载等协议若与统一 JSON 契约冲突，应明确记录边界并单独设计，不能自动改为 HTTP 200 JSON。

## 请求、响应与 DTO

- 按业务文档定义 `api/request_body/`、`api/response_body/`；Swagger 的外层响应模型在 `api/response_model/`，必须与实际输出一致。
- 供 `application/` 使用的共享响应/DTO 模型统一沉淀在 `application/dto/`，`api/response_body/` 按需重导出，确保 `application/` 不反向导入 `api/`（由 `FB011` 强制检查）。
- 校验和类型转换放在模型中。大整数 ID 在 HTTP 请求和响应中使用十进制字符串，内部按领域类型转换；兼容传入整数时明确校验范围，拒绝布尔值、浮点数和非法字符串，不能静默截断。前端已经丢失的精度无法由后端恢复。
- 字段提供非空且符合类型的 `Field(..., examples=[...])`。数组字段的一个完整示例为 `examples=[[2025, 2024]]`；标量字段使用 `examples=[2025]`。枚举文档基于 `infrastructure/core/enum_var.py` 给出值及含义，示例与校验使用同一枚举定义。
- DTO 按接口输出裁剪、补充字段，支持组合跨领域数据；不直接暴露 ORM 对象或内部敏感字段。

## 仓储接口与实现

- 仓储仅提供应用服务、领域服务需要的单领域 CRUD、查询和批量持久化能力；不承载跨领域判断或业务编排。目录仍保持在 `domain/repo/`（接口在 `domain/repo/interfaces/`）。
- 接口类说明全局职责和通用约束；公开方法完整说明业务意图、参数、返回值及领域异常（无异常也明确说明）。分页、排序、幂等、空值或事务等特殊行为按需补充。接口不暴露 ORM、Session、SQL 或表结构细节。
- 签名、类型注解、实现、调用方和测试保持一致。实现 docstring 只补充持久化策略、查询算法、数据库兼容或性能注意事项，不复制接口契约。
- 实现必须基于异步 SQLAlchemy 2.0（`AsyncSession`）编写，统一使用 `await self.db.execute(select(...))`、`update(...)`、`delete(...)`、`insert(...)` 表达式与 `await self.flush()`，禁止在异步请求链路中退回同步 `self.db.query(...)` 或 `scoped_session`。批量插入使用 `await self.db.execute(insert(Model), data_list)` 或 `await self.batch_upsert(...)`。
- CPU 密集型操作（如 `bcrypt` 密码哈希/校验）与同步外部 SDK I/O（如同步对象存储上传）必须通过 `anyio.to_thread.run_sync` 卸载到工作线程，禁止阻塞事件循环；Redis 操作统一使用 `redis.asyncio`。
- 事务提交与回滚由请求级异步 `get_db()` 统一托管，Celery Worker 与维护脚本使用独立同步 `celery_db()` / `init_sync_database()`；涉及多个仓储的原子性时可配合 `await self.flush()` 或嵌套 savepoint。

## 应用服务

- 编排 repo、service、request、response，处理单领域业务规则，可发布异步事件和通知。
- 成功及异常分支均通过 `generate_response` 生成统一响应，再返回 `model_dump()`；不得手工拼接状态码和错误字典。
- 不调用 `db.commit()`、`db.rollback()` 或直接执行 SQL。

## 领域服务

- 用于第三方接口调用、跨领域业务协作，或值得独立封装的复杂领域算法；普通单领域逻辑由应用服务完成，不强制新增 service。
- 接口类说明职责与协作边界，跨领域服务明确涉及领域；公开方法说明输入、输出、失败语义及特殊约束。
- 实现仅补充规则组合、算法或外部协议策略，避免重复接口文档；不包含 HTTP 响应拼装或容器获取。

## 配置与枚举

- 可配置项统一维护于 `infrastructure/config/`，通过 `infrastructure/core/settings.py` 中的配置模型加载。第三方 URL、调用参数等从配置读取，禁止硬编码在业务代码中；凭据使用已有环境变量/密钥机制，不写入仓库。
- 所有枚举统一定义于 `infrastructure/core/enum_var.py`，禁止在业务模块重复定义。
