# DocuMind AI

[![CI](https://github.com/jepannyaa/documind-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/jepannyaa/documind-ai/actions/workflows/ci.yml)

Turn documents into searchable, understandable, actionable knowledge.

DocuMind AI is a self-hosted document intelligence platform. Upload documents, parse and OCR them, search them semantically with RAG, chat with cited answers, compare documents side by side, and extract structured data — all on your own infrastructure.

## What it is

DocuMind AI ingests your documents (PDF, Office files, images, plain text, CSV), runs OCR where needed, splits them into chunks, embeds those chunks into a PostgreSQL vector store (pgvector), and gives you:

- **RAG search** — semantic search across your document library with cited results.
- **Chat with citations** — ask questions and get answers grounded in your documents, with per-claim source references.
- **Document comparison** — side-by-side comparison of two documents with highlighted differences.
- **Structured extraction** — define a schema and pull structured fields out of documents.

It runs entirely locally by default: the built-in extractive mode makes no external network calls and needs no API keys. If you want LLM-powered generation or embeddings, point it at any [OI]-compatible chat/embeddings endpoint via environment variables.

## Philosophy

Documents hold the most valuable knowledge in most organizations — and the least accessible. DocuMind AI exists to turn documents into searchable, understandable, actionable knowledge, while keeping that knowledge under your control.

## Features

- Upload and parse PDF, DOCX, XLSX/XLS, PNG/JPG/TIFF, TXT, CSV
- OCR via Tesseract (English + Indonesian language packs included)
- Chunking with configurable size and overlap
- Embeddings stored in PostgreSQL 16 + pgvector
- Semantic (RAG) search with source citations
- Chat with document-grounded answers and citations
- Document comparison
- Structured extraction from documents
- Local extractive AI mode (no external calls, no API key required) or any [OI]-compatible provider
- Inline execution mode (no Redis needed) or Celery + Redis for background processing
- Workspace isolation and upload validation
- Self-hosted: documents stay on your filesystem

## Architecture

```
┌──────────────┐     ┌──────────────────────────────────────────────┐
│  Web (Next)  │────▶│              API (FastAPI)                   │
│ localhost:3000│     │  upload / parse / OCR / search / chat        │
└──────────────┘     └──────┬───────────────────┬───────────────────┘
                            │                   │
                   ┌────────▼────────┐  ┌───────▼──────────┐
                   │ PostgreSQL 16   │  │ Redis + Celery    │
                   │ + pgvector      │  │ (optional: celery │
                   │ documents,      │  │  EXECUTION_MODE;  │
                   │ chunks, vectors │  │  inline works     │
                   └─────────────────┘  │  without Redis)   │
                                        └──────────────────┘
                            │
                   ┌────────▼────────┐
                   │ Local filesystem│  (storage abstraction;
                   │ document files  │   S3 planned)
                   └─────────────────┘
```

## Requirements

- Docker and Docker Compose (recommended path), **or**:
- Python 3.12 (managed with [uv](https://docs.astral.sh/uv/)) for the backend
- Node.js 22 for the frontend
- PostgreSQL 16 with the pgvector extension
- Tesseract OCR with `eng` and `ind` language packs
- Redis (only when `EXECUTION_MODE=celery`)

## Quick start

```bash
cp .env.example .env
docker compose up -d --build
```

- Web UI: http://localhost:3000
- API: http://localhost:8000 (interactive docs at `/docs`)

## Configuration

Configuration is via `.env` (copy from `.env.example`). Key variables:

| Variable | Default | Description |
|---|---|---|
| `DOCUENV` | `development` | Environment name (`development` / `production`). |
| `SECRET_KEY` | `change-me-...` | Secret used for signing. **Change this.** |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` | API bind address and port. |
| `EXECUTION_MODE` | `inline` | `inline` = process in the API process (no Redis needed); `celery` = background workers via Redis + Celery. |
| `DATABASE_URL` | `postgresql+psycopg://documind:documind@localhost:5432/documind` | PostgreSQL connection string (pgvector required). |
| `STORAGE_DIR` | `./data/storage` | Local directory where uploaded files are stored. |
| `MAX_UPLOAD_MB` | `50` | Maximum upload size in megabytes. |
| `ALLOWED_EXTENSIONS` | `pdf,docx,...` | Comma-separated allowlist of upload file extensions. |
| `OCR_ENGINE` | `tesseract` | OCR engine. |
| `OCR_LANGUAGES` | `eng+ind` | Tesseract language packs. |
| `TESSERACT_CMD` | `/usr/bin/tesseract` | Path to the tesseract binary. |
| `LLM_PROVIDER` | `none` | `none` = local extractive mode (no external calls). Otherwise the name of your [OI]-compatible provider config. |
| `LLM_BASE_URL` | _(empty)_ | Base URL of an [OI]-compatible chat endpoint, e.g. `https://api.example.com/v1`. |
| `LLM_API_KEY` | _(empty)_ | API key for the chat endpoint. Never commit real keys. |
| `LLM_MODEL` | _(empty)_ | Chat model name. |
| `EMBEDDING_PROVIDER` | `local` | `local` = deterministic hashing embedder (no network). Otherwise an [OI]-compatible embeddings endpoint. |
| `EMBEDDING_BASE_URL` | _(empty)_ | Base URL of the embeddings endpoint. |
| `EMBEDDING_API_KEY` | _(empty)_ | API key for the embeddings endpoint. |
| `EMBEDDING_MODEL` | _(empty)_ | Embeddings model name. |
| `CHUNK_SIZE` | `1200` | Chunk size (characters). |
| `CHUNK_OVERLAP` | `200` | Chunk overlap (characters). |
| `RETRIEVAL_TOP_K` | `5` | Number of chunks retrieved per query. |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed CORS origins. |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection (celery mode only). |

See [docs/configuration.md](docs/configuration.md) for full details, including AI provider setup.

## Usage

1. Open http://localhost:3000 and upload a document (or `POST /api/v1/documents` with a multipart file).
2. Wait for parsing/OCR to complete (inline mode processes during upload; celery mode via the worker).
3. Search your library, ask questions in chat, compare two documents, or run structured extraction.

### Running without Docker

```bash
make install   # installs backend (uv) and frontend (npm) dependencies
make migrate   # create/apply database schema
make api       # FastAPI on :8000
make web       # Next.js on :3000
```

For local development without PostgreSQL, `EXECUTION_MODE=inline` works with a SQLite fallback.

## API reference

The API exposes REST endpoints under `/api/v1` for documents, chunks/search, chat, comparison, and extraction. Interactive, always-accurate docs are served by FastAPI at http://localhost:8000/docs. A curated endpoint reference lives in [docs/api-reference.md](docs/api-reference.md).

## Self-hosting & data privacy

DocuMind AI is designed to be self-hosted. Your documents and embeddings stay on your machine: files are stored on the local filesystem and vectors in your own PostgreSQL database.

**Documents stay local unless you configure an external LLM or embeddings provider.** In the default local extractive mode, no document content, chunks, or queries leave your machine. When you configure `LLM_BASE_URL` / `EMBEDDING_BASE_URL`, chunks and queries relevant to answering your request are sent to that endpoint — choose providers you trust, and review their data-retention policies.

## Development

```bash
make install
make migrate
make api        # terminal 1
make web        # terminal 2
```

- Backend: `apps/api` — FastAPI, Python 3.12, SQLAlchemy 2, Alembic
- Frontend: `apps/web` — Next.js 15, TypeScript, Tailwind CSS

See [docs/development.md](docs/development.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Testing

```bash
make test      # backend pytest suite
```

CI runs backend tests (with Tesseract installed) and a frontend build on every push and pull request to `main` (see [.github/workflows/ci.yml](.github/workflows/ci.yml)).

## Contributing

Contributions are welcome! Read [CONTRIBUTING.md](CONTRIBUTING.md) to get started. Please follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## License

[Apache-2.0](LICENSE)
