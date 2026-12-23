# 快速开始

本页帮助你在 **30 秒内** 从零启动 FastBrace 后端服务

默认开发环境配置已内置 **SQLite + 内存缓存 + 本地文件存储**，**无需安装 MySQL、Redis 或 Docker**

Windows / macOS / Linux 均可直接上手体验。





## 环境要求

开始前只需准备两项基础工具：

- **Git**：用于拉取代码

- **[uv](https://docs.astral.sh/uv/)**：现代 Python 依赖与虚拟环境管理工具（自动管理 Python 3.10+，中文安装指南可参考 [uv 中文文档](https://hellowac.github.io/uv-zh-cn/getting-started/installation/)）

  

如尚未安装 `uv`，执行对应系统命令并**重新打开终端**：

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

输入 `uv --version` 看到版本号即表示安装成功。



## 第 1 步：克隆项目并安装依赖

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace

# 一键创建虚拟环境并安装全部依赖
uv sync --all-extras
```

> **提示**：使用 `uv run <命令>` 时会自动调用项目内 `.venv`，**Windows / macOS / Linux 均无需手动激活虚拟环境**。



## 第 2 步：一键初始化数据库与权限

无需手动建库或导入 SQL，直接执行两条跨平台初始化命令：

```bash
# 1. 自动创建本地 SQLite 数据库（fastbrace_dev.db）、建表并创建默认超级管理员
uv run python scripts/init_database.py

# 2. 自动初始化权限资源树与前端动态路由元数据
uv run python scripts/permission_init.py
```

默认超级管理员账号：

- **用户名**：`admin`
- **密码**：`admin123456`

> 生产环境请务必第一时间修改默认管理员密码。



## 第 3 步：启动服务并验证第一个接口

```bash
# 启动 API 服务（默认监听 127.0.0.1:8000）
uv run python main.py server api
```

终端出现 `Uvicorn running on http://127.0.0.1:8000` 即启动成功！打开浏览器验证：

1. **健康检查**：访问 `http://127.0.0.1:8000/health`，数据库与缓存状态均为 `healthy`；

   

1. **交互式接口文档**：访问 `http://127.0.0.1:8000/docs`；



## 可选：切换到 MySQL / PostgreSQL、Redis 与云存储

完成本地体验后，如需对接真实 MySQL / PostgreSQL、外部 Redis 或云对象存储，直接修改 `infrastructure/config/settings.dev.yaml`（推荐新建 `infrastructure/config/settings.local.yaml` 覆盖，避免本地配置污染 Git）：

### 切换数据库与 Redis

```yaml
# infrastructure/config/settings.local.yaml
db:
  drivername: "mysql+pymysql"       # 或 "postgresql+asyncpg"
  host: "localhost"
  port: 3306
  username: "root"
  password: "PASSWORD"
  database: "FastBrace_dev"

redis_db:
  backend: "redis"                  # 从默认 "memory" 切换为外部 Redis
  host: "127.0.0.1"
  port: 6379
  password: ""
```

> 如需用 Docker 快速拉起本地 MySQL 与 Redis：
>
> ```bash
> docker run -d --name fastbrace-mysql -p 3306:3306 -e MYSQL_ROOT_PASSWORD=PASSWORD mysql:8.0
> docker run -d --name fastbrace-redis -p 6379:6379 redis:7
> ```

### 切换文件存储（`local` / `aliyun_oss` / `s3`）

通过 `object_storage.provider` 一键切换，业务代码零改动：

```yaml
# 阿里云 OSS
object_storage:
  provider: "aliyun_oss"
  access_key: "YOUR_ALIYUN_ACCESS_KEY"
  secret_key: "YOUR_ALIYUN_SECRET_KEY"
  endpoint: "oss-cn-beijing.aliyuncs.com"
  bucket_name: "FastBrace-dev"
  object_domain: "https://static.example.com/"
  upload_path: "uploads/"

# 或 S3 兼容存储（AWS S3 / Cloudflare R2 / MinIO，需额外安装 boto3）
# object_storage:
#   provider: "s3"
#   access_key: "YOUR_S3_ACCESS_KEY"
#   secret_key: "YOUR_S3_SECRET_KEY"
#   endpoint: "https://<account-id>.r2.cloudflarestorage.com"
#   bucket_name: "fastbrace-uploads"
#   region: "auto"
#   object_domain: "https://cdn.example.com/"
#   upload_path: "uploads/"
```

> 如需体验异步事件总线或定时任务（需切换为外部 Redis 后启动）：
>
> ```bash
> uv run python main.py server events
> uv run python main.py server cron_jobs
> ```

## 常见问题

### 1. 提示 `uv` 命令找不到

先按上方「环境要求」完成安装，关闭当前终端后**重新打开终端**，执行 `uv --version` 确认生效。

### 2. 国内依赖下载缓慢或超时

执行 `uv sync` 时指定国内镜像源即可：

```bash
UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/ uv sync --all-extras
```

### 3. 启动服务时报 8000 端口被占用

启动时通过 `--port` 指定其他端口：

```bash
uv run python main.py server api --port 8001
```

### 4. 切换 MySQL / Redis 后连接失败

确认本机或 Docker 中的 MySQL / Redis 已正常启动，并核对 `settings.local.yaml`（或 `settings.dev.yaml`）中的 `host`、`port` 与 `password`。

### 5. 依赖冲突或虚拟环境异常

删除 `.venv` 目录后重新执行 `uv sync --all-extras` 即可干净重建。

## 下一步

- 对接开源前端项目：[Vben Admin](/practice/vben-admin)、[Pure Admin](/practice/pure-admin)、[Arco Design Pro](/practice/arco-admin)、[shadcn-admin](/practice/shadcn-admin)
- 了解项目定位与核心亮点：[为什么选择 FastBrace](/intro/why-FastBrace)
- 了解整体分层设计：[架构指南](/advanced/architecture/domain-layer)
- 用 AI 帮你写规范业务模块：[Skill 指南](/advanced/engineering/skill)
