# 静态检查与边界

## 工具分工

| 来源                           | 负责内容                                          |
| ------------------------------ | ------------------------------------------------- |
| `pyproject.toml` 的 Ruff 配置  | Python 语法、导入、基础风格及常见缺陷             |
| `pyproject.toml` 的 mypy 配置  | 类型检查与目录边界                                |
| `scripts/check_layer_style.py` | 下列 FB 规则，基于 AST 和 token，只读、不加载应用 |
| Makefile / pre-commit          | 组合执行检查；mdformat 检查 Markdown，包括 skill  |

`make lint` 只读检查，`make lint-fix` 修复 Ruff 和 Markdown 可修复项，`make format` 仅运行 Ruff 自动修复。项目未启用 `ruff format`，不要用它覆盖本项目 API 语句空行约定。`make agent-finish` 先修复再检查；`make layer-style` 可单独检查分层风格。

## 自定义检查范围

默认检查 `api/*.py` 中由当前文件创建的 FastAPI `APIRouter` 注册的 HTTP 函数，以及 `domain/repo/interfaces/*.py`、`domain/service/interfaces/*.py` 中定义的接口。支持默认值形式和 `Annotated` 形式的 Depends、导入别名及多行调用。辅助函数、请求模型、WebSocket 和动态路由注册不在路由检查范围内。

| 编号  | 自动检查                                                                                                                                                                  |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FB000 | 目标文件无法解析                                                                                                                                                          |
| FB001 | 非 `request` 与路由路径参数 `{param}` 外的参数必须用 Depends 注入；禁止可变参数                                                                                           |
| FB002 | 每个 return 使用 `JSONResponse(status_code=HTTP_200_OK, content=result)`（`/health` 及 `/health/*` 探针契约豁免）                                                         |
| FB003 | 路由必须有非空 docstring                                                                                                                                                  |
| FB004 | 路由函数体不得包含注释 token，字符串中的 `#` 不视为注释                                                                                                                   |
| FB005 | 路由同级完整语句之间恰好一个空行（含 docstring 后）；相邻顶层函数之间恰好两个空行，装饰器计入函数；不拆开多行表达式                                                       |
| FB006 | 接口类和公开方法必须有非空 docstring                                                                                                                                      |
| FB010 | `domain/**` 不得反向导入 `api`、`application`、`entrance` 或 `event_handlers`；纯领域模块（除 `domain/repo/*.py` 实现外）不得导入 `sqlalchemy` 或 `infrastructure.models` |
| FB011 | `application/**` 不得导入任何 `api`、`entrance` 或 `event_handlers` 模块                                                                                                  |
| FB012 | `infrastructure/**` 不得反向导入业务上层（显式路由装配入口 `infrastructure/core/routers.py` 除外）                                                                        |

检查器不自动重命名参数或重写返回值，避免改变接口契约。无需请求参数的接口可只接收依赖。FB001 仅验证签名形状，不能证明 `request` 类型符合业务需求；FB006 仅验证文档存在，不能证明契约完整。

按文件定位可运行 `uv run python scripts/check_layer_style.py api/role.py`。不维护隐藏的历史豁免或自动生成基线；旧接口违规同样报告。迁移健康探针、下载、回调等特殊协议前，先确认响应契约；需要豁免时应增加有理由和测试的显式规则，不能为了 lint 把它们改成业务 JSON 响应。

## 仍需审查与测试

[modules.md](modules.md) 中的职责边界、接口契约语义、模型/SQL 一致性、ID 校验与序列化、Swagger 示例、统一响应生成、仓储事务、配置和枚举集中管理尚不由 FB 检查器自动验证。不能将 lint 通过当作这些要求已满足。文件/类命名按 [project.md](project.md) 审查；本检查器不恢复旧文档中已删除的文件头要求。
