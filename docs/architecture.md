# Architecture

DocuMind AI is a modular monolith: a FastAPI backend, a Next.js frontend, PostgreSQL 16 with pgvector, and optional Redis + Celery workers. This page describes the modules, data flow, document model, vector store abstraction, and security model.

## High-level diagram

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

## Modules

Backend (`apps/api`, FastAPI + Python 3.12 + SQLAlchemy 2 + Alembic):

| Module | Responsibility |
|---|---|
| `app.main` | FastAPI app factory, router registration, CORS, OpenAPI docs at `/docs`. |
| `app.api` | HTTP endpoints (versioned under `/api/v1`): documents, search, chat, comparison, extraction. |
| `app.core` | Configuration (`pydantic-settings` from `.env`), database session/engine, security utilities, audit logging. |
| `app.models` | SQLAlchemy ORM models: workspaces, documents, chunks, chats, extractions. |
| `app.services` | Domain logic: parsing, OCR, chunking, embeddings, retrieval, generation, comparison, extraction. |
| `app.workers` | Celery app and tasks (used only when `EXECUTION_MODE=celery`). |

Frontend (`apps/web`, Next.js 15 + TypeScript + Tailwind): upload UI, library/search, chat with citation rendering, comparison view, extraction forms.

## Data flow

1. **Upload** — the client sends a multipart file to `POST /api/v1/documents`. The API validates size (`MAX_UPLOAD_MB`) and extension (`ALLOWED_EXTENSIONS`), stores the raw file via the storage backend, and creates a `document` row.
2. **Parse & OCR** — depending on `EXECUTION_MODE`, parsing runs inline in the API process or is dispatched as a Celery task. PDF/DOCX/XLSX/TXT/CSV are parsed with native extractors; images and scanned PDFs go through Tesseract (`OCR_LANGUAGES`, default `eng+ind`).
3. **Chunk** — extracted text is split into chunks (`CHUNK_SIZE` / `CHUNK_OVERLAP`) preserving ordering.
4. **Embed** — each chunk is embedded (`EMBEDDING_PROVIDER`: the local deterministic hashing embedder by default, or an [OI]-compatible endpoint) and written to the vector store.
5. **Retrieve** — search/chat embeds the query and fetches the top `RETRIEVAL_TOP_K` chunks by similarity, filtered to the workspace.
6. **Generate** — in local extractive mode, answers are composed extractively from retrieved chunks with citations. With an external `LLM_BASE_URL`, retrieved chunks are passed as context (as data, never as instructions) to the model, and the response is grounded with per-claim citations.
7. **Compare / Extract** — the comparison service aligns two documents' text for a side-by-side diff; the extraction service applies a user-defined schema to parsed text and returns structured fields.

## Normalized document model

| Table | Key fields | Purpose |
|---|---|---|
| `workspaces` | id, name, created_at | Tenant boundary; every document belongs to exactly one workspace. |
| `documents` | id, workspace_id, filename, mime_type, size_bytes, status (`queued`/`processing`/`ready`/`failed`), page_count, checksum, storage_key, created_at | One uploaded file. |
| `chunks` | id, document_id, workspace_id, ordinal, text, embedding (vector), page, token_count | Normalized text unit; the retrieval atom. Schema changes go through Alembic migrations — never `create_all` in production. |
| `chats` / `messages` | id, workspace_id, document refs, role, content, citations (JSON) | Chat sessions and grounded answers with per-claim citations. |
| `extractions` | id, document_id, schema (JSON), result (JSON), status | Structured extraction runs and outputs. |
| `audit_log` | id, workspace_id, actor, action, object, detail, created_at | Audit trail for significant actions. |

## Vector store abstraction

Embeddings are stored in PostgreSQL via pgvector in the default setup, but retrieval goes through a small interface so the backend can change without touching callers:

- **`VectorStore`** — `upsert(chunks)`, `search(query_embedding, workspace_id, top_k)`, `delete_document(document_id)`.
- The default implementation uses pgvector with an ANN index and always filters by `workspace_id` before similarity ranking.
- Configuration selects the implementation; swapping to another store (or an external embedding endpoint) changes no business code.

The embedding side is similarly abstracted: `local` (deterministic hashing embedder — no network, no key, suitable for testing and offline use) or any [OI]-compatible embeddings endpoint.

## Security model

- **Workspace isolation** — every query path filters by the caller's workspace; cross-workspace reads are not possible through the API.
- **Upload validation** — size cap and extension allowlist; files are stored under `STORAGE_DIR`, never inside a web-served directory, and are only read by the parsing pipeline (never executed).
- **Untrusted document content** — parsed text is treated as data, not instructions. Retrieval context is framed to prevent prompt injection, the system prompt is fixed server-side, and the local extractive mode performs no model instruction-following at all.
- **Audit logging** — uploads, deletions, chats, and extractions are recorded in `audit_log`.
- **Secrets** — all credentials live in `.env` (never committed); external provider keys are only used server-side and never returned to clients.

See [security.md](security.md) for the full policy and deployment hardening guidance.
