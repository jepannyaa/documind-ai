# Contributing to DocuMind AI

Thanks for your interest in contributing! This document covers how to set up a development environment, our conventions, and how to submit changes.

## Code of Conduct

By participating in this project you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).

## Getting started

1. **Fork and clone** the repository.
2. **Install dependencies**:

   ```bash
   cp .env.example .env
   make install        # backend (uv) + frontend (npm)
   make migrate        # set up the database schema
   ```

3. **Run the stack locally**:

   ```bash
   make api            # backend on http://localhost:8000
   make web            # frontend on http://localhost:3000
   ```

   For a database-free start, keep `EXECUTION_MODE=inline` — a SQLite fallback is used when PostgreSQL is unavailable.

## Development workflow

- Create a feature branch from `main`: `git checkout -b feat/my-feature`.
- Keep changes focused; one logical change per pull request.
- **Backend** (`apps/api`): FastAPI, Python 3.12, SQLAlchemy 2, Alembic. Format and lint with:

  ```bash
  make format         # ruff format
  make lint           # ruff check
  ```

- **Frontend** (`apps/web`): Next.js 15, TypeScript, Tailwind CSS. Ensure `npm run build` passes.
- Schema changes require an Alembic migration — do not rely on `create_all`.
- Update documentation (README or `docs/`) when you change behavior, add an endpoint, or add an environment variable.

## Testing

```bash
make test            # backend pytest suite
```

Please add tests for new features and bug fixes. Tests that touch OCR or document parsing should not depend on network access. CI runs the backend tests (with `tesseract-ocr` plus `eng`/`ind` language packs) and a frontend build on every push and PR to `main`.

## Commit and PR guidelines

- Write clear commit messages (imperative mood, e.g. "Add chunk overlap setting").
- Fill out the pull request template, including what changed and how you tested it.
- Reference related issues (`Fixes #123`).
- Ensure CI is green before requesting review.

## Reporting bugs and requesting features

- Bugs: open an issue using the **bug report** template with steps to reproduce and your environment details.
- Features: use the **feature request** template and describe the problem you're solving, not just the solution.
- Security issues: **do not** open a public issue — follow [SECURITY.md](SECURITY.md).

## Project structure

```
apps/api        FastAPI backend (Python 3.12, SQLAlchemy 2, Alembic)
apps/web        Next.js 15 frontend (TypeScript, Tailwind)
docs/           Project documentation
infrastructure/ Dockerfiles and deployment assets
```

## Licensing

By contributing, you agree that your contributions are licensed under the Apache-2.0 License that covers this project.
