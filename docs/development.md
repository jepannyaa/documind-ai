# Development Guide

How to set up a development environment, navigate the codebase, and work on DocuMind AI.

## Project layout

```
apps/api        FastAPI backend (Python 3.12, SQLAlchemy 2, Alembic)
apps/web        Next.js 15 frontend (TypeScript, Tailwind CSS)
docs/           Project documentation
infrastructure/ Dockerfiles (api.Dockerfile, web.Dockerfile)
examples/       Example scripts and data
```

## First-time setup

```bash
cp .env.example .env
make install    # uv sync --all-extras in apps/api; npm install in apps/web
make migrate    # create/apply the database schema
```

By default `EXECUTION_MODE=inline`, so no Redis is needed for development. Without PostgreSQL, the backend falls back to SQLite — useful for tests and quick iteration, but not for production.

## Running the stack

```bash
make api        # FastAPI with --reload on http://localhost:8000 (docs at /docs)
make web        # Next.js dev server on http://localhost:3000
make worker     # only needed when EXECUTION_MODE=celery
```

## Backend

Stack: FastAPI, Python 3.12, SQLAlchemy 2 (typed ORM), Alembic migrations, pytest.

- **Config** lives in `app/core` (`pydantic-settings`, loaded from `.env`).
- **Models** in `app/models`; **domain logic** in `app/services` (parsing, OCR, chunking, embeddings, retrieval, comparison, extraction); **routes** in `app/api`.
- Keep business logic out of route handlers so services stay testable.
- Add OCR/document handling code defensively — parsed content is untrusted input.

### Migrations

Schema changes go through Alembic — never rely on `create_all` for schema changes:

```bash
cd apps/api
uv run alembic revision --autogenerate -m "add table x"
cd ../.. && make migrate
```

### Format, lint, test

```bash
make format     # ruff format on app + tests
make lint       # ruff check
make test       # pytest -q
```

Tests run offline: use the local embedding provider (`EMBEDDING_PROVIDER=local`) and small fixture documents. Tests that exercise OCR should not require network access.

## Frontend

Stack: Next.js 15, TypeScript, Tailwind CSS.

```bash
cd apps/web
npm run dev     # dev server
npm run build   # production build (CI runs this)
npm run lint    # ESLint
```

The API base URL comes from `NEXT_PUBLIC_API_URL` (set to `http://localhost:8000` in `docker-compose.yml`).

## Docker images

Backend image: `infrastructure/docker/api.Dockerfile` (installs Tesseract + `eng`/`ind` language packs). Frontend image: `infrastructure/docker/web.Dockerfile`. Rebuild with `docker compose up -d --build`.

## CI

`.github/workflows/ci.yml` runs on push and PR to `main`:

- **backend**: ubuntu-latest → install uv, install `tesseract-ocr tesseract-ocr-eng tesseract-ocr-ind` → `uv sync` in `apps/api` → `ruff check` → `pytest`.
- **web**: node 22 → `npm ci` in `apps/web` → `next build`.

## Conventions

- Branches: `feat/…`, `fix/…`, `docs/…`, `chore/…` from `main`.
- Keep PRs focused; update docs when behavior, endpoints, or env vars change.
- Do not commit `.env`, `data/`, or real API keys. See CONTRIBUTING.md for the full workflow.
