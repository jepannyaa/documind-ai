# Installation

Three ways to run DocuMind AI: Docker Compose (recommended), local development, or a minimal local setup without PostgreSQL.

## Prerequisites (manual installs)

- Python 3.12 with [uv](https://docs.astral.sh/uv/)
- Node.js 22
- PostgreSQL 16 with the **pgvector** extension (skip if using the SQLite fallback)
- Tesseract OCR with `eng` and `ind` language packs
- Redis (only if `EXECUTION_MODE=celery`)

### Installing Tesseract

```bash
# Debian/Ubuntu
sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-ind

# macOS (Homebrew)
brew install tesseract tesseract-lang

# Fedora
sudo dnf install tesseract tesseract-langpack-eng tesseract-langpack-ind
```

Verify: `tesseract --version` and `tesseract --list-langs` should show `eng` and `ind`.

## Option 1 — Docker Compose (recommended)

```bash
cp .env.example .env
docker compose up -d --build
```

This starts:

| Service | Image | Address |
|---|---|---|
| web | built from `infrastructure/docker/web.Dockerfile` | http://localhost:3000 |
| api | built from `infrastructure/docker/api.Dockerfile` | http://localhost:8000 (docs at `/docs`) |
| worker | same API image, Celery worker command | — |
| postgres | `pgvector/pgvector:pg16` | 127.0.0.1:5432 |
| redis | `redis:7-alpine` | 127.0.0.1:6379 |

All service ports are bound to `127.0.0.1`. Uploaded files live in the `appdata` volume; database data in `pgdata`.

Useful commands:

```bash
docker compose logs -f api      # follow API logs
docker compose down             # stop everything
docker compose pull && docker compose up -d --build   # update
```

## Option 2 — Local development

```bash
cp .env.example .env
make install    # backend: uv sync in apps/api; frontend: npm install in apps/web
make migrate    # create/apply database schema
make api        # FastAPI on http://localhost:8000
make web        # Next.js on http://localhost:3000
```

Point `DATABASE_URL` in `.env` at your PostgreSQL instance (must have pgvector installed):

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

If you use Celery mode, also run the worker:

```bash
make worker
```

## Option 3 — Minimal setup without PostgreSQL

Set `EXECUTION_MODE=inline` in `.env`. When PostgreSQL is unavailable, the backend falls back to SQLite for metadata (vector search uses the local embedding provider's in-process implementation). This mode is intended for evaluation and development, not production.

## Verify the installation

1. Open http://localhost:8000/docs — the OpenAPI page should load.
2. Open http://localhost:3000 — the web UI should load.
3. Upload a test document; its status should reach `ready`.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `Could not translate host name "postgres"` in API logs | You ran the API outside Docker with a Docker-internal `DATABASE_URL`. Use `localhost:5432` locally. |
| `function vector_cosine_ops does not exist` / pgvector errors | pgvector is not installed in your database. Use the `pgvector/pgvector:pg16` image or `CREATE EXTENSION vector;`. |
| `TesseractNotFoundError` / OCR produces nothing | Tesseract is missing or `TESSERACT_CMD` points to the wrong binary. Install tesseract-ocr with `eng`+`ind` packs and set `TESSERACT_CMD=/usr/bin/tesseract`. |
| Upload rejected | File exceeds `MAX_UPLOAD_MB` or its extension is not in `ALLOWED_EXTENSIONS`. |
| Documents stay `queued` | `EXECUTION_MODE=celery` but no worker/Redis is running. Start `make worker` (and Redis), or set `EXECUTION_MODE=inline`. |
| Web loads but API calls fail with CORS errors | Set `CORS_ORIGINS` to the web origin you are browsing from, then restart the API. |
| Port already in use | Change `API_PORT`/web port, or stop the conflicting process (`docker compose down` if using Docker). |
