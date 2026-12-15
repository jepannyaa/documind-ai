"""Celery app: same processing service, invoked as a task."""

from __future__ import annotations

from celery import Celery

from app.config import settings

celery_app = Celery(
    "documind",
    broker=settings.execution_mode and __import__("os").environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=__import__("os").environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
)


@celery_app.task(name="documind.process_document")
def process_document_task(document_id: int) -> str:
    from app.models import get_session_factory
    from app.services.processing import process_document

    db = get_session_factory()()
    try:
        process_document(db, document_id)
    finally:
        db.close()
    return f"processed {document_id}"
