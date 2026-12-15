# DocuMind AI Roadmap

This roadmap describes planned work in phases. Items are directional, not commitments — priorities shift based on community feedback. Feature requests are welcome via the issue tracker.

## Phase 1 — Core platform (shipped in v0.1.0)

- [x] Upload, parse, and OCR pipeline (PDF, DOCX, XLSX, images, TXT, CSV; Tesseract eng+ind)
- [x] Chunking and embeddings in PostgreSQL 16 + pgvector
- [x] RAG search with cited sources
- [x] Chat with citations
- [x] Document comparison
- [x] Structured extraction
- [x] Local extractive AI mode (no external calls) + [OI]-compatible providers
- [x] Inline execution mode; optional Redis + Celery
- [x] Docker Compose deployment

## Phase 2 — Hardening and operability

- [ ] Production-grade authentication (user accounts, sessions/API keys, password reset)
- [ ] Multi-workspace management UI and role-based access control
- [ ] S3-compatible storage backend (the storage abstraction is already in place)
- [ ] Background job dashboard: queue depth, retries, failure visibility
- [ ] Metrics and observability endpoints (Prometheus-compatible)
- [ ] Backup/restore guidance and tooling for storage + database

## Phase 3 — Document intelligence depth

- [ ] Table-aware parsing and extraction for PDFs and spreadsheets
- [ ] Layout-aware chunking (headings, sections, page structure)
- [ ] Additional OCR languages and automatic language detection
- [ ] Hybrid retrieval (vector + full-text with reranking)
- [ ] Answer confidence and "no answer found" handling improvements
- [ ] Comparison enhancements: semantic diff, change summaries

## Phase 4 — Scale and ecosystem

- [ ] Multi-tenant deployment hardening (per-tenant storage paths, quotas)
- [ ] Bulk import and connectors (shared drives, object storage, email attachments)
- [ ] Webhooks and an SDK for programmatic access
- [ ] Evaluation harness for retrieval and answer quality
- [ ] Plugin interface for custom parsers, extractors, and providers

## Ongoing (not phase-bound)

- Performance: indexing throughput, retrieval latency
- Documentation completeness and accuracy
- Security posture: dependency updates, coordinated disclosures
