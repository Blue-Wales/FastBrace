# 工程化工具

## 工程化工具链

| 工具           | 作用                                                                      | 配置位置                       |
| -------------- | ------------------------------------------------------------------------- | ------------------------------ |
| uv             | 依赖与虚拟环境管理                                                        | `pyproject.toml` / `uv.lock`   |
| Ruff           | Python 静态检查、导入排序                                                 | `pyproject.toml`               |
| mypy           | Python 类型检查                                                           | `pyproject.toml`               |
| 分层风格守卫   | AST 路由契约检查（`FB001`–`FB006`）与 DDD 跨层导入守卫（`FB010`–`FB012`） | `scripts/check_layer_style.py` |
| pytest         | 单元测试、仓库约定测试与异步接口测试                                      | `pyproject.toml`               |
| pytest-asyncio | 异步测试支持                                                              | `pyproject.toml`               |
| httpx          | 接口测试客户端                                                            | `pyproject.toml`               |
| mdformat       | Markdown 文档格式校验                                                     | `pyproject.toml`               |
| Makefile       | 一键执行脚本入口（lint、test、layer-style、docs 等）                      | `Makefile`                     |
| Docker/Compose | 容器化部署                                                                | `deploy/`                      |
| GitHub Actions | 开源 CI 质量门禁与生产 CD 流水线                                          | `.github/workflows/`           |

## 一键命令

```bash
# 安装全部开发依赖
uv sync --all-extras

# 检查代码规范、类型、AST 分层守卫与文档格式
make lint

# 自动修复可修复的 Ruff 与 Markdown 格式问题
make lint-fix

# 自动修复并复检全部静态门禁（推荐在 AI 编码完成后执行）
make agent-finish

# 仅执行 Ruff 自动修复
make format

# 仅执行类型检查
make typecheck

# 仅检查 AST 路由风格与 DDD 跨层导入约束
make layer-style

# 执行单元测试套件
make test

# 安装并运行提交前检查
uv run pre-commit install
make pre-commit
```

`make lint-fix` 会自动执行 Ruff 静态修复和 Markdown 格式化。无法自动修复的架构与类型规则（如 `FB001`–`FB012` 或 Mypy 报错）会输出精确的文件与行号供手动调整。
