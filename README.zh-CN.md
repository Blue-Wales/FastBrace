# FastBrace

<p align="center">
  <img src="assets/FastBrace.png" alt="FastBrace" width="820" />
</p>

<p align="center">
  <em>FastBrace is a lightweight and high-performance scaffolding framework built based on Fastapi.</em>
</p>
<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.109%2B-009688?logo=fastapi&logoColor=white"></a>
  <a href="https://docs.astral.sh/uv/"><img alt="uv" src="https://img.shields.io/badge/uv-ready-111827"></a>
</p>
<p align="center">
  <img alt="Architecture" src="https://img.shields.io/badge/architecture-DDD-2563EB">
  <img alt="API Docs" src="https://img.shields.io/badge/API-OpenAPI%20%7C%20Swagger-85EA2D?logo=swagger&logoColor=111827">
  <img alt="Database" src="https://img.shields.io/badge/database-SQLite%20%7C%20MySQL%20%7C%20PostgreSQL-4479A1">
  <img alt="Container" src="https://img.shields.io/badge/container-Docker-2496ED?logo=docker&logoColor=white">
</p>

<div align="center">

[English](./README.md) | **简体中文**

</div>

## 介绍

FastBrace是一个基于Python**高性能异步框架Fastapi构建的轻量级脚手架**，目标是为开发企业级后台管理项目提供开箱即用的解决方案， 帮助你快速、高效的完成企业级高性能接口开发

## 🌟 主流开源前端中后台生态对接

| 开源中后台前端                                                            | 技术栈                                    | 实战对接文档                                                                                                     |
| :------------------------------------------------------------------------ | :---------------------------------------- | :--------------------------------------------------------------------------------------------------------------- |
| **[vue-vben-admin](https://github.com/vbenjs/vue-vben-admin)**            | Vue 3 + TypeScript + Ant Design Vue       | [本地阅读](./docs/cn/practice/vben-admin.md) · [在线文档](https://docs.fastbrace.online/practice/vben-admin)     |
| **[vue-pure-admin](https://github.com/pure-admin/vue-pure-admin)**        | Vue 3 + TypeScript + Element Plus         | [本地阅读](./docs/cn/practice/pure-admin.md) · [在线文档](https://docs.fastbrace.online/practice/pure-admin)     |
| **[Arco Design Pro](https://github.com/arco-design/arco-design-pro-vue)** | Vue 3 + TypeScript + Arco Design          | [本地阅读](./docs/cn/practice/arco-admin.md) · [在线文档](https://docs.fastbrace.online/practice/arco-admin)     |
| **[shadcn-admin](https://github.com/satnaing/shadcn-admin)**              | React + TypeScript + Tailwind + shadcn/ui | [本地阅读](./docs/cn/practice/shadcn-admin.md) · [在线文档](https://docs.fastbrace.online/practice/shadcn-admin) |

<table width="100%">
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/cn/vben-admin/01-dynamic-menu.png" alt="vue-vben-admin 对接 FastBrace 动态菜单实景" width="100%" />
      <br /><sub><b>vue-vben-admin（Vue 3）</b> — 后端驱动动态菜单与层级角色权限树</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/cn/shadcn-admin/02-dashboard-menu.png" alt="shadcn-admin 对接 FastBrace 实景" width="100%" />
      <br /><sub><b>shadcn-admin（React）</b> — 实时权限侧边栏与多角色一键热切换</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/cn/pure-admin/pure-admin.png" alt="vue-pure-admin 对接 FastBrace 实景" width="100%" />
      <br /><sub><b>vue-pure-admin（Vue 3）</b> — 完整用户增删改查、头像上传与按钮级权限</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/cn/arco-admin/arco-admin.png" alt="Arco Design Pro 对接 FastBrace 实景" width="100%" />
      <br /><sub><b>Arco Design Pro（Vue 3）</b> — 后端路由树映射与细粒度权限控制</sub>
    </td>
  </tr>
</table>

## 架构概览

<p align="center">
  <img src="assets/FastBrace-architecture-cn.jpg" alt="FastBrace DDD 分层架构图" width="780" />
</p>

## 文档说明

在线文档地址： [点我查看](https://docs.fastbrace.online/)

本地启动文档开发服务器：

```bash
cd docs && npm install && npm run docs:dev
```

## 快速开始

### 环境要求

- Python 3.10+
- MySQL 8.x（默认开发配置已内置 SQLite 零配置体验，可按需切换）
- Redis 6+（默认开发配置已内置内存缓存，可按需切换）
- uv

### 安装依赖

```bash
uv sync --all-extras
```

如果当前环境尚未安装 uv：

```bash
pip install uv
```

### 启动 API

```bash
uv run python scripts/init_database.py
uv run python scripts/permission_init.py
uv run python main.py server api
```

访问：

- Swagger: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Health Check: `http://127.0.0.1:8000/health`

### 启动事件总线

```bash
uv run python main.py server events
```

### 启动定时任务

```bash
uv run python main.py server cron_jobs
```

## License

[MIT](LICENSE)

## 贡献

欢迎提交 Issue 和 Pull Request。建议贡献前先运行：

```bash
make agent-finish
make test
```
