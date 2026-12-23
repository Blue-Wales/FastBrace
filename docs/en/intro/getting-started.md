# Getting Started

Get FastBrace running locally in **30 seconds** — from cloning the repo to testing your first login and dynamic permission tree in Swagger UI.

The default development config (`infrastructure/config/settings.dev.yaml`) ships with **SQLite (`aiosqlite`) + in-memory cache + local file storage**, so **no MySQL, Redis, or Docker installation is required** on Windows, macOS, or Linux.

```text
Clone & uv sync  →  Initialize DB & Permissions  →  Launch & Test API
```

## Requirements

You only need two tools to start:

- **Git**
- **[uv](https://docs.astral.sh/uv/)** (automatically manages Python 3.10+ and `.venv`)

If `uv` is not installed yet, run the command for your OS and **reopen your terminal**:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Verify installation with `uv --version`.

## Step 1: Clone & Install Dependencies

```bash
git clone https://github.com/Blue-Wales/FastBrace.git
cd FastBrace

# Create .venv and install all dependencies
uv sync --all-extras
```

> **Tip**: Running `uv run ...` automatically uses `.venv` on Windows, macOS, and Linux — no manual virtualenv activation needed.

## Step 2: Initialize Database & Permissions

Run the cross-platform, idempotent setup scripts (no manual SQL required):

```bash
# 1. Create local SQLite database (fastbrace_dev.db), tables, and default super-admin
uv run python scripts/init_database.py

# 2. Seed module/action permission resources and frontend route metadata
uv run python scripts/permission_init.py
```

Default super-admin credentials:

- **Username**: `admin`
- **Password**: `admin123456`

> Always change the default credentials immediately in production environments.

## Step 3: Start the Server & Verify in Swagger

```bash
# Start the API server (defaults to 127.0.0.1:8000)
uv run python main.py server api
```

Once you see `Uvicorn running on http://127.0.0.1:8000`, open your browser:

1. **Health check**: `http://127.0.0.1:8000/health` — both `database` and `redis` report `healthy`;
1. **Interactive API docs**: `http://127.0.0.1:8000/docs`;
1. **Test login & permission tree**: Expand `POST /login`, click **Try it out**, submit `admin` / `admin123456`, paste the returned `access_token` into **Authorize**, and call `GET /permissions/user/detailed` to inspect the full menu and action permission tree.

## Optional: Switch to MySQL / PostgreSQL, Redis, or Cloud Storage

When you are ready to connect external services, override `settings.dev.yaml` by creating `infrastructure/config/settings.local.yaml` (gitignored):

### Switch Database & Redis

```yaml
# infrastructure/config/settings.local.yaml
db:
  drivername: "mysql+pymysql"       # or "postgresql+asyncpg"
  host: "localhost"
  port: 3306
  username: "root"
  password: "PASSWORD"
  database: "FastBrace_dev"

redis_db:
  backend: "redis"                  # Switch from default "memory" to external Redis
  host: "127.0.0.1"
  port: 6379
  password: ""
```

> Need local MySQL and Redis quickly with Docker?
>
> ```bash
> docker run -d --name fastbrace-mysql -p 3306:3306 -e MYSQL_ROOT_PASSWORD=PASSWORD mysql:8.0
> docker run -d --name fastbrace-redis -p 6379:6379 redis:7
> ```

### Switch File Storage (`local` / `aliyun_oss` / `s3`)

Switch providers via `object_storage.provider` with zero code changes:

```yaml
# S3-compatible storage (AWS S3 / Cloudflare R2 / MinIO; install boto3 first)
object_storage:
  provider: "s3"
  access_key: "YOUR_S3_ACCESS_KEY"
  secret_key: "YOUR_S3_SECRET_KEY"
  endpoint: "https://<account-id>.r2.cloudflarestorage.com"  # Optional for AWS S3
  bucket_name: "fastbrace-uploads"
  region: "auto"
  object_domain: "https://cdn.example.com/"
  upload_path: "uploads/"

# Or Aliyun OSS
# object_storage:
#   provider: "aliyun_oss"
#   access_key: "YOUR_ALIYUN_ACCESS_KEY"
#   secret_key: "YOUR_ALIYUN_SECRET_KEY"
#   endpoint: "oss-cn-beijing.aliyuncs.com"
#   bucket_name: "FastBrace-dev"
#   object_domain: "https://static.example.com/"
#   upload_path: "uploads/"
```

> Optional background workers (requires external Redis):
>
> ```bash
> uv run python main.py server events
> uv run python main.py server cron_jobs
> ```

## Troubleshooting

### 1. `uv` command not found

Install `uv` from the Requirements section above, open a **new terminal window**, and verify with `uv --version`.

### 2. Slow or timed-out package downloads

Override the PyPI mirror when syncing:

```bash
UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/ uv sync --all-extras
```

### 3. Port 8000 already in use

Start the server on a different port:

```bash
uv run python main.py server api --port 8001
```

### 4. Connection errors after switching to MySQL / Redis

Confirm your MySQL / Redis service is running and that `host`, `port`, and `password` in `settings.local.yaml` (or `settings.dev.yaml`) match.

### 5. Corrupted virtual environment

Delete `.venv` and run `uv sync --all-extras` to rebuild cleanly.

## Next Steps

- Integrate with open-source admin frontends: [Vben Admin](/en/practice/vben-admin), [Pure Admin](/en/practice/pure-admin), [Arco Design Pro](/en/practice/arco-admin), [shadcn-admin](/en/practice/shadcn-admin)
- Explore production highlights: [Why FastBrace](/en/intro/why-FastBrace)
- Learn the DDD architecture: [Architecture Guide](/en/advanced/architecture/domain-layer)
- Build modules faster with AI: [Skill Guide](/en/advanced/engineering/skill)
