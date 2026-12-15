# Changelog

All notable changes to DocuMind AI are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-15

Initial release.

### Added

- Document upload with validation (size limit, extension allowlist) and local filesystem storage behind a storage abstraction (S3-ready).
- Document parsing pipeline: text extraction for PDF, DOCX, XLSX/XLS, TXT, CSV; Tesseract OCR (English + Indonesian) for images and scanned PDFs.
- Chunking with configurable chunk size and overlap.
- Embeddings and semantic search backed by PostgreSQL 16 + pgvector, with a vector store abstraction.
- Local extractive AI mode — the default — with no external network calls and no API key required; optional [OI]-compatible chat and embeddings providers via environment variables (`LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBEDDING_*`).
- RAG search API with cited sources.
- Chat with documents: grounded answers with per-claim citations.
- Document comparison: side-by-side comparison of two documents.
- Structured extraction: define a schema and extract structured fields from documents.
- Execution modes: `inline` (no Redis required) or `celery` (Redis + Celery workers).
- Workspace isolation and audit logging.
- FastAPI backend (Python 3.12, SQLAlchemy 2, Alembic migrations) and Next.js 15 + TypeScript + Tailwind frontend.
- Interactive API documentation at `/docs`.
- Docker Compose quick start (`pgvector/pgvector:pg16`, Redis 7, API, worker, web).
- CI: backend lint + tests (with Tesseract) and frontend build on push/PR to `main`.
- Documentation: architecture, installation, configuration, API reference, development, security, roadmap.

[0.1.0]: https://github.com/documind-ai/documind/releases/tag/v0.1.0
