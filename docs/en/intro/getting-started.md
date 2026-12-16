# Getting Started

This guide gets FastBrace running locally in **5 minutes** — from zero setup to verifying your first login and permission tree request in Swagger UI.

```text
Start MySQL & Redis  →  Clone & uv sync  →  Check Dev Config  →  Run Init Scripts  →  Launch & Test API
```

## Step 1: Prerequisites

Make sure you have:

- **Git**
- **Python 3.10+** (if you install `uv`, it manages Python versions automatically)
- **[uv](https://docs.astral.sh/uv/)** (modern Python dependency and virtualenv manager)
- **MySQL 8.x & Redis 6+** (see the one-line Docker option below for zero manual setup)

### Install `uv` (if not installed)

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Reopen your terminal and verify with `uv --version`.

### Start MySQL & Redis (Pick One)

#### Option A: One-Line Docker Setup (Recommended for Beginners)

If Docker Desktop is installed, launch MySQL 8 and Redis with defaults matching `settings.dev.yaml` in 10 seconds:

```bash
# Start MySQL 8 (password: PASSWORD, matches settings.dev.yaml)
docker run -d --name fastbrace-mysql \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=PASSWORD \
  mysql:8.0

# Start Redis (no password, port 6379)
docker run -d --name fastbrace-redis \
  -p 6379:6379 \
  redis:7
```

#### Option B: Use Existing Local MySQL / Redis

If MySQL 8.x and Redis 6+ are already running locally, simply fill in your credentials in Step 3.

## Step 2: Clone & Install Dependencies

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace

# Create .venv and install all dependencies
uv sync --all-extras
```

> **Tip**: Running commands via `uv run ...` automatically uses `.venv` without manual activation. If you prefer activating manually:
>
> - macOS / Linux: `source .venv/bin/activate`
> - Windows (cmd / PowerShell): `.venv\Scripts\activate`
> - Windows (Git Bash): `source .venv/Scripts/activate`

## Step 3: Check Local Configuration

Local development reads `infrastructure/config/settings.dev.yaml`. If you used Option A (Docker), ensure `redis_db.password` is empty and move on; otherwise update these two sections:

```yaml
# infrastructure/config/settings.dev.yaml
db:
  drivername: 'mysql+pymysql'
  host: "localhost"
  port: 3306
  username: "root"
  password: "PASSWORD"        # Your MySQL password
  database: "FastBrace_dev"   # Created automatically in Step 4 if missing

redis_db:
  host: "localhost"
  port: 6379
  password: ""                # Leave empty if no local password
```

> `rsa.enabled` defaults to `false` in `settings.dev.yaml` so you can test plaintext login immediately in Swagger. Enable RSA before deploying to production (see [Encryption](/en/advanced/encryption)).

## Step 4: Initialize Database & Permissions

FastBrace includes idempotent initialization scripts — **no manual database creation or SQL imports required**:

```bash
# 1. Create database, tables, and default super-admin account
uv run python scripts/init_database.py

# 2. Populate permission resources and frontend route metadata
uv run python scripts/permission_init.py
```

Default super-admin credentials created by the script:

- **Username**: `admin`
- **Password**: `admin123456`

> Always change the default credentials immediately in production environments.

## Step 5: Start the Server & Verify Your First Request

```bash
# Start the API server (defaults to 127.0.0.1:8000)
uv run python main.py server api
```

Once you see `Uvicorn running on http://127.0.0.1:8000`, verify in your browser:

1. **Health check**: `http://127.0.0.1:8000/health`
1. **Interactive API docs**: `http://127.0.0.1:8000/docs`
1. **Test login**: Expand `POST /login`, click **Try it out**, and submit:

```json
{
  "username": "admin",
  "password": "admin123456"
}
```

Copy the returned `access_token` into Swagger's **Authorize** button and call `GET /permissions/user/detailed` to inspect the full route, menu, and action permission tree.

> Optional background workers (not required for initial API testing):
>
> ```bash
> uv run python main.py server events
> uv run python main.py server cron_jobs
> ```

## Troubleshooting

### 1. `uv` command not found

Install `uv` using the command in Step 1, then open a **new terminal window** and verify with `uv --version`.

### 2. Slow or timed-out package downloads

Override the PyPI mirror when syncing:

```bash
UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/ uv sync --all-extras
```

### 3. `init_database.py` fails with MySQL connection errors

Confirm MySQL is running (`docker ps` if using Docker) and that `db` settings in `infrastructure/config/settings.dev.yaml` match your instance.

### 4. `/login` fails with Redis connection errors

Confirm Redis is running on port `6379` and `redis_db.password` in `settings.dev.yaml` matches your Redis configuration (`""` when no password is set).

### 5. Windows PowerShell blocks `.venv\Scripts\activate`

Use `uv run python ...` directly (no activation needed), or allow local scripts with `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.

### 6. Port 8000 already in use

Stop the conflicting process or start on another port:

```bash
uv run python main.py server api --port 8001
```

### 7. Corrupted virtual environment

Delete `.venv` and run `uv sync --all-extras` to rebuild cleanly.

## Next Steps

- Integrate with open-source admin frontends: [Vben Admin](/en/practice/vben-admin), [Pure Admin](/en/practice/pure-admin), [Arco Design Pro](/en/practice/arco-admin), [shadcn-admin](/en/practice/shadcn-admin)
- Learn about FastBrace's positioning and core capabilities: [About FastBrace](/en/intro/about)
- Learn the DDD architecture: [Architecture Guide](/en/advanced/architecture/domain-layer)
- Build modules faster with AI: [Skill Guide](/en/advanced/engineering/skill)
