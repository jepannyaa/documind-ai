"""DB bootstrap: create_all for sqlite dev; postgres uses Alembic migrations."""

from __future__ import annotations

from sqlalchemy import inspect

from app.models import Base, get_engine


def ensure_schema() -> None:
    """Create all tables when the database has none (sqlite dev bootstrap).
    For postgres, schema is managed by Alembic — but create_all with checkfirst
    is safe for dev too."""
    engine = get_engine()
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    expected = {
        "users", "workspaces", "workspace_members", "documents", "document_pages",
        "document_sections", "document_tables", "document_chunks", "embeddings",
        "conversations", "messages", "extraction_schemas", "extraction_results",
        "comparisons", "processing_jobs", "audit_logs",
    }
    if not expected.issubset(existing):
        Base.metadata.create_all(engine)
