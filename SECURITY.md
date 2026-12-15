# Security Policy

## Supported versions

DocuMind AI is in early development. Security fixes are applied to the latest release on `main`. Please always run the most recent version.

## Reporting a vulnerability

**Do not open a public issue for a suspected security vulnerability.**

Instead, report privately:

- Email: security@documind.local (replace with the project's actual contact address)
- Include: a description of the issue, affected components/endpoints, steps or a proof of concept to reproduce, and your assessment of impact/severity.

You will receive an acknowledgment within 5 business days. We aim to triage, fix, and publish an advisory in a coordinated fashion; we will keep you informed throughout and credit you in the disclosure (unless you prefer to remain anonymous).

## Security model overview

Full details in [docs/security.md](docs/security.md). Highlights:

- **Authentication & workspaces** — requests are authenticated; every document, chunk, and query is scoped to a workspace, and API queries are filtered by workspace so one workspace cannot read another's data.
- **Upload validation** — uploads are limited by size (`MAX_UPLOAD_MB`) and extension allowlist (`ALLOWED_EXTENSIONS`); files are stored outside the web root and never executed.
- **Prompt injection** — document content is untrusted input. Retrieved chunks are framed as data, never as instructions, and the system prompt is fixed server-side. Local extractive mode (the default) does not execute or relay model instructions at all. Treat LLM output as untrusted: cited answers should be verified against the referenced sources before acting on them.
- **Audit logging** — significant actions (upload, delete, chat, extraction) are logged for audit purposes.
- **Data locality** — documents stay on your filesystem and in your PostgreSQL database. Content leaves the machine only when you explicitly configure an external LLM/embeddings provider.

## Deployment recommendations

- Change `SECRET_KEY` from the default value.
- Keep the database, Redis, API, and web behind a firewall or private network; the compose file binds service ports to `127.0.0.1`.
- Serve the web UI and API over HTTPS in production (reverse proxy such as nginx or Caddy with TLS).
- Do not commit `.env` files or API keys; use your platform's secret management.
- Keep PostgreSQL and Tesseract patched; run `docker compose pull` periodically.
