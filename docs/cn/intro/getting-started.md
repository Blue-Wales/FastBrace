# 快速开始

本页帮助你在 **5 分钟内** 从零启动 FastBrace 后端服务，并在浏览器中跑通第一次登录与权限树接口调用。即使你是第一次接触 FastAPI 或 `uv`，照着下方步骤一步步执行即可顺利运行。

## 第 1 步：准备基础环境

开始前确认本机已安装：

- **Git**：用于拉取代码
- **Python 3.10+**（若已安装 `uv`，`uv` 会自动管理 Python 版本，无需手动折腾）
- **[uv](https://docs.astral.sh/uv/)**：现代 Python 依赖与虚拟环境管理工具（中文安装说明可参考 [uv 中文文档](https://hellowac.github.io/uv-zh-cn/getting-started/installation/)）
- **MySQL 8.x & Redis 6+**（见下方推荐的 Docker 一键启动方式，省去手动安装配置）

### 快速安装 `uv`（如尚未安装）

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

安装完成后**重新打开终端**，输入 `uv --version` 看到版本号即表示成功。

### 准备 MySQL 与 Redis（二选一）

#### 方式 A：Docker 一键拉起（最推荐，小白零配置）

如果你电脑已安装 Docker Desktop，直接运行下面两条命令，即可完成MYSQL和Redis配置，⚠️： 可按需修改下方命令中容器名称和密码信息

```bash
# 启动 MySQL 8（密码为 PASSWORD，与 settings.dev.yaml 默认值一致）
docker run -d --name fastbrace-mysql \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=PASSWORD \
  mysql:8.0

# 启动 Redis（无密码，默认 6379 端口）
docker run -d --name fastbrace-redis \
  -p 6379:6379 \
  redis:7
```

#### 方式 B：使用本机已有的 MySQL / Redis

如果本机已经装好了 MySQL 8.x 和 Redis 6+，确保服务处于启动状态即可，下一步在配置文件里填入你的账号密码。

## 第 2 步：克隆项目并安装依赖

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace

# 一键创建虚拟环境并安装全部依赖（首次运行约 30 秒）
uv sync --all-extras
```

> **提示**：使用 `uv run <命令>` 时，`uv` 会自动使用项目内的 `.venv` 虚拟环境，**无需手动激活**。如果你习惯手动激活虚拟环境，可按系统执行：
>
> - macOS / Linux：`source .venv/bin/activate`
> - Windows（cmd / PowerShell）：`.venv\Scripts\activate`
> - Windows（Git Bash）：`source .venv/Scripts/activate`

## 第 3 步：检查本地配置

本地开发默认读取 `infrastructure/config/settings.dev.yaml`。如果你用的是「方式 A（Docker 一键启动）」，确认 `redis_db` 密码为空即可直接跳过；如果你用的是本机数据库，只需修改以下两处：

```yaml
# infrastructure/config/settings.dev.yaml
db:
  drivername: 'mysql+pymysql'
  host: "localhost"
  port: 3306
  username: "root"
  password: "PASSWORD"        # 改为你的 MySQL 密码
  database: "FastBrace_dev"   # 库不存在时，下一步脚本会自动创建

redis_db:
  host: "localhost"
  port: 6379
  password: ""                # 本地无密码留空即可
```

> 默认开发配置中 `rsa.enabled: false`，方便本地直接用明文密码在 Swagger 中联调；上线前再按[加密通信](/advanced/encryption)开启 RSA。

## 第 4 步：一键初始化数据库与权限

FastBrace 内置了幂等初始化脚本，**不需要手动建库、不需要手动执行 SQL**：

```bash
# 1. 自动创建数据库、建表并初始化超级管理员账号
uv run python scripts/init_database.py

# 2. 自动初始化权限资源树与前端路由元数据
uv run python scripts/permission_init.py
```

初始化完成后，系统会自动创建默认超级管理员账号：

- **用户名**：`admin`
- **密码**：`admin123456`

> 生产环境请务必第一时间修改默认管理员密码。

## 第 5 步：启动服务并验证第一个接口

```bash
# 启动 API 服务（默认监听 127.0.0.1:8000）
uv run python main.py server api
```

终端出现 `Uvicorn running on http://127.0.0.1:8000` 即表示启动成功！打开浏览器依次验证：

1. **健康检查**：访问 `http://127.0.0.1:8000/health`，看到正常返回即服务就绪；
1. **交互式接口文档**：访问 `http://127.0.0.1:8000/docs`；
1. **调通登录接口**：在 Swagger 中找到 `POST /login`，点击 **Try it out**，输入：

```json
{
  "username": "admin",
  "password": "admin123456"
}
```

执行后会返回 `access_token` 与 `refresh_token`。将 `access_token` 填入 Swagger 右上角 **Authorize** 按钮，再调用 `GET /permissions/user/detailed`，即可看到完整的菜单路由与按钮权限树。

> 如需同时体验异步事件总线或定时任务，可另开终端按需启动（入门联调阶段非必需）：
>
> ```bash
> uv run python main.py server events
> uv run python main.py server cron_jobs
> ```

## 常见问题

### 1. 提示 `uv` 命令找不到

**原因**：未安装 `uv`，或安装后未将其加入系统 PATH。

**解决**：先按本文第 1 步完成安装，关闭当前终端后**重新打开一个终端**，执行 `uv --version` 确认可用。

### 2. 依赖下载缓慢或超时

**原因**：国内网络访问默认 PyPI 源不稳定。

**解决**：在执行 `uv sync` 时临时指定国内镜像源：

```bash
UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/ uv sync --all-extras
```

或在 `pyproject.toml` / `uv.toml` 中长期配置阿里云/清华镜像源。

### 3. `init_database.py` 报错 `Access denied` 或 `Can't connect to MySQL server`

**原因**：MySQL 服务未启动，或 `infrastructure/config/settings.dev.yaml` 中的 `host / port / username / password` 与本机不匹配。

**解决**：确认 MySQL 已启动（Docker 方式可执行 `docker ps` 查看 `fastbrace-mysql` 是否为 `Up`），并核对 `settings.dev.yaml` 中的 `db` 配置。

### 4. 调用 `/login` 报 Redis 连接错误

**原因**：Redis 服务未启动，或 `settings.dev.yaml` 中 `redis_db.password` 与本地 Redis 实际密码不一致。

**解决**：确认 Redis 正在运行（默认端口 6379），本机无密码时将 `redis_db.password` 设为 `""`。

### 5. Windows 下无法激活虚拟环境

**原因**：PowerShell 默认执行策略禁止运行激活脚本，或激活命令与当前终端类型不匹配。

**解决**：优先直接使用 `uv run python ...`（无需手动激活）。若需手动激活：

- cmd 或 PowerShell 使用 `.venv\Scripts\activate`
- Git Bash 使用 `source .venv/Scripts/activate`
- PowerShell 报「禁止运行脚本」时先执行 `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### 6. 启动服务时报端口被占用

**原因**：8000 端口已被本机其他程序占用。

**解决**：结束占用进程，或启动时指定其他端口：

```bash
uv run python main.py server api --port 8001
```

### 7. 依赖冲突或环境状态异常

**原因**：多次安装、切换分支等原因导致依赖状态不一致。

**解决**：删除 `.venv` 目录后重新执行 `uv sync --all-extras` 重建环境。

## 下一步

- 对接开源前端项目：[Vben Admin](/practice/vben-admin)、[Pure Admin](/practice/pure-admin)、[Arco Design Pro](/practice/arco-admin)、[shadcn-admin](/practice/shadcn-admin)
- 了解项目定位与核心能力：[项目简介](/intro/about)
- 了解整体分层设计：[架构指南](/advanced/architecture/domain-layer)
- 用 AI 帮你写规范业务模块：[Skill 指南](/advanced/engineering/skill)
