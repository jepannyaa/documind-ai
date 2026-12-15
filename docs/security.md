# Security

This document describes DocuMind AI's security model and the hardening we recommend for self-hosted deployments. To report a vulnerability, follow [SECURITY.md](../SECURITY.md) — do not open a public issue.

## Authentication and workspace isolation

- API requests are authenticated per deployment configuration; anonymous access to document data is not part of the intended model.
- Every document, chunk, chat, and extraction belongs to exactly one **workspace**. All queries — including vector similarity search — filter by the caller's workspace **before** ranking, so one workspace can never retrieve or read another's content through the API.
- The workspace is the tenant boundary. Future work adds user accounts and role-based access control within workspaces (see the roadmap).

## Upload validation

- Uploads are capped by `MAX_UPLOAD_MB` (default 50 MB) and restricted to `ALLOWED_EXTENSIONS` (default: `pdf,docx,xlsx,xls,png,jpg,jpeg,tif,tiff,txt,csv`).
- Uploaded files are written under `STORAGE_DIR`, which is **not** a web-served directory. Files are only read by the parsing pipeline; they are never executed.
- Parsing libraries are treated as an attack surface: untrusted input, defensive error handling, and dependency updates.

## Prompt injection stance

Document content is untrusted input, and documents are a classic prompt-injection vector (instructions hidden in text that a model might follow). Our stance:

- Retrieved chunks are framed as **data, never as instructions**; the system prompt is fixed server-side and cannot be altered by document content.
- The default **local extractive mode** performs no instruction-following at all — answers are composed from retrieved text, so injected instructions have no execution channel.
- When an external LLM is configured, treat its output as untrusted. Answers carry citations; verify claims against the cited source before acting on them, especially for legal, financial, or compliance decisions.

## Audit logging

Significant actions — uploads, deletions, chat requests, extraction runs — are recorded in the `audit_log` table with actor, action, object, and timestamp. Operators should ship these logs to their central logging system in production.

## Data privacy

- Documents stay on your filesystem (`STORAGE_DIR`) and embeddings in your PostgreSQL database. Nothing leaves the machine in the default configuration (`LLM_PROVIDER=none`, `EMBEDDING_PROVIDER=local`).
- When you configure external providers (`LLM_BASE_URL`, `EMBEDDING_BASE_URL`), retrieved chunks and queries are sent to those endpoints. Choose providers you trust and review their data-retention policies; the API keys are used only server-side and never returned to clients.
- Switching embedding providers changes the vector space — re-embed existing documents after changing `EMBEDDING_*` settings.

## Secrets handling

- All configuration lives in `.env`, which is git-ignored. Never commit `.env` or API keys.
- Change `SECRET_KEY` from its default before any real deployment.
- Prefer your platform's secret manager over plaintext `.env` where possible.

## Deployment hardening checklist

- [ ] Set a strong random `SECRET_KEY`.
- [ ] Serve the web UI and API over HTTPS (nginx/Caddy reverse proxy with TLS).
- [ ] Keep PostgreSQL, Redis, and the API on a private network; the provided compose file already binds ports to `127.0.0.1`.
- [ ] Restrict `CORS_ORIGINS` to the origins you actually serve.
- [ ] Regularly update base images (`docker compose pull`) and OS packages, including Tesseract.
- [ ] Back up `STORAGE_DIR` and the PostgreSQL database; store backups encrypted.
- [ ] Monitor `audit_log` for unexpected activity.

## Vulnerability disclosure

Reports go to the security contact in [SECURITY.md](../SECURITY.md). We practice coordinated disclosure: acknowledge within 5 business days, fix, and publish an advisory with credit to the reporter (unless anonymity is requested).
