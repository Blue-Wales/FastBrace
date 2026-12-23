# Contributing to FastBrace / 参与 FastBrace 贡献

Thank you for your interest in contributing to **FastBrace**! Whether you are fixing a bug, improving documentation, or proposing a new architecture feature, your contributions are welcome.

感谢你关注并参与 **FastBrace** 开源项目！无论是修复缺陷、完善文档还是提出架构优化建议，我们都非常欢迎。

## Development Setup / 本地开发环境准备

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace
uv sync --all-extras
```

## Coding & Architecture Conventions / 编码与分层规范

1. **DDD Layer Boundaries / 分层依赖边界**:
   - `domain/` must never import from `api/`, `application/`, `entrance/`, or `event_handlers/` (`FB010`).
   - `application/` must not import route modules from `api/`, `entrance/`, or `event_handlers/` (`FB011`).
   - `infrastructure/` must not import business upper layers except `infrastructure/core/routers.py` (`FB012`).
1. **English-Only Code Comments & Docstrings / 纯英文代码注释**:
   - Write all `#` comments, Python docstrings, CLI help strings, and config/script comments in concise, idiomatic **English only**.
   - Inside `api/*.py` route functions, follow `FB003`/`FB004`: place an English description in the docstring and avoid `#` inline comments inside route bodies.
1. **AI Skill Guidelines / AI 编码规范同步**:
   - Follow [skills/SKILL.md](skills/SKILL.md) and keep `.agents/skills/` mirrored whenever updating `skills/`.

## Before Opening a Pull Request / 提交 PR 前检查

Please run the full quality and test suite locally before submitting:

```bash
make agent-finish
make test
```

If you modified files under `docs/`, also verify the VitePress build:

```bash
make docs-build
```
