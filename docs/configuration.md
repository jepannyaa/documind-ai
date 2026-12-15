# Configuration

DocuMind AI is configured entirely through environment variables, typically via a `.env` file (copy `.env.example`). Values apply to the API process, the Celery worker (if enabled), and the web container as noted.

## General

| Variable | Default | Applies to | Description |
|---|---|---|---|
| `DOCUENV` | `development` | API | Environment name (`development` / `production`). |
| `SECRET_KEY` | `change-me-to-a-long-random-string` | API | Secret used for signing. **Must be changed in production** to a long random string. |
| `API_HOST` | `0.0.0.0` | API | Bind address. |
| `API_PORT` | `8000` | API | Bind port. |
| `EXECUTION_MODE` | `inline` | API, worker | `inline` = parse/embed in the API process (no Redis required); `celery` = dispatch to Redis + Celery workers. |
| `CORS_ORIGINS` | `http://localhost:3000` | API | Comma-separated list of allowed CORS origins. |

## Database

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://documind:documind@localhost:5432/documind` | SQLAlchemy connection string. The Docker compose file injects its own value (`postgres:5432`). PostgreSQL 16 with the pgvector extension is required for vector search; a SQLite fallback is used when PostgreSQL is unreachable and `EXECUTION_MODE=inline`. |

## Storage

| Variable | Default | Description |
|---|---|---|
| `STORAGE_DIR` | `./data/storage` | Directory where uploaded files are stored (Docker: `/data/storage` on the `appdata` volume). The storage layer is abstracted so S3-compatible backends can be added later. |
| `MAX_UPLOAD_MB` | `50` | Maximum accepted upload size in megabytes. |
| `ALLOWED_EXTENSIONS` | `pdf,docx,xlsx,xls,png,jpg,jpeg,tif,tiff,txt,csv` | Comma-separated extension allowlist for uploads. |

## OCR

| Variable | Default | Description |
|---|---|---|
| `OCR_ENGINE` | `tesseract` | OCR engine used for images and scanned PDFs. |
| `OCR_LANGUAGES` | `eng+ind` | Tesseract language packs passed to `--lang`. |
| `TESSERACT_CMD` | `/usr/bin/tesseract` | Path to the tesseract binary. |

## AI providers

By default DocuMind AI runs in **local extractive mode**: no external network calls, no API key needed. Document content stays on your machine.

To use LLM generation and/or external embeddings, point DocuMind AI at any [OI]-compatible (OpenAI-compatible) chat-completions endpoint:

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `none` | `none` = local extractive mode (no external calls). Any other value selects the [OI]-compatible provider path. |
| `LLM_BASE_URL` | _(empty)_ | Base URL of the chat endpoint, e.g. `https://api.example.com/v1`. |
| `LLM_API_KEY` | _(empty)_ | Bearer API key. **Never commit real keys** — keep them in `.env` or your secret manager. |
| `LLM_MODEL` | _(empty)_ | Chat model name served by the endpoint. |
| `EMBEDDING_PROVIDER` | `local` | `local` = deterministic hashing embedder (no network). Any other value selects an [OI]-compatible embeddings endpoint. |
| `EMBEDDING_BASE_URL` | _(empty)_ | Base URL of the embeddings endpoint. |
| `EMBEDDING_API_KEY` | _(empty)_ | Bearer API key for embeddings. |
| `EMBEDDING_MODEL` | _(empty)_ | Embeddings model name. |

Privacy note: with an external LLM/embeddings provider configured, retrieved chunks and queries are sent to that endpoint. With `LLM_PROVIDER=none` and `EMBEDDING_PROVIDER=local`, nothing leaves your machine. Switching embedding providers changes the vector space — re-embed existing documents after switching.

## Retrieval

| Variable | Default | Description |
|---|---|---|
| `CHUNK_SIZE` | `1200` | Chunk size in characters. |
| `CHUNK_OVERLAP` | `200` | Overlap between consecutive chunks in characters. |
| `RETRIEVAL_TOP_K` | `5` | Number of chunks retrieved per query. |

## Redis (celery mode only)

| Variable | Default | Description |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis broker/result backend. Ignored when `EXECUTION_MODE=inline`. |

## Frontend

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Set in `docker-compose.yml` for the web container — where the browser reaches the API. |

## Configuration recipes

**Fully offline (default):**
```
LLM_PROVIDER=none
EMBEDDING_PROVIDER=local
EXECUTION_MODE=inline
```

**External LLM, local embeddings, background workers:**
```
LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=my-model
EMBEDDING_PROVIDER=local
EXECUTION_MODE=celery
REDIS_URL=redis://localhost:6379/0
```
