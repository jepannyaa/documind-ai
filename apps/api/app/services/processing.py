"""Document processing pipeline: parse -> persist structure -> chunk -> embed -> summarize."""

from __future__ import annotations

from packages.embeddings import get_embedding_provider
from packages.llm import get_llm_provider
from packages.parsers import parse_file
from packages.vectordb import get_vector_store
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Document,
    DocumentChunk,
    DocumentPage,
    DocumentSection,
    DocumentTable,
    EmbeddingRow,
    ProcessingJob,
)


def process_document(db: Session, document_id: int) -> None:
    """Full pipeline. Sets document.status; on failure sets status=failed with error text."""
    doc = db.get(Document, document_id)
    if doc is None:
        return
    job = db.query(ProcessingJob).filter(ProcessingJob.document_id == document_id).order_by(ProcessingJob.id.desc()).first()
    try:
        doc.status = "processing"
        if job is not None:
            job.status = "processing"
        db.commit()

        with open(doc.file_path, "rb") as f:
            data = f.read()
        if doc.mime.startswith("image/"):
            from packages.ocr import TesseractOCR

            ocr = TesseractOCR(languages=settings.ocr_languages)
        else:
            ocr = None
        norm = parse_file(doc.original_filename, data, ocr_engine=ocr)

        # Clear previous structure (reprocess)
        doc.pages.clear()
        doc.sections.clear()
        doc.tables.clear()
        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        db.query(EmbeddingRow).filter(EmbeddingRow.document_id == doc.id).delete()

        # Pages
        page_texts: dict[int, list[str]] = {}
        section_texts: dict[str, list[str]] = {}
        for item in norm.items:
            loc = item.location
            if item.kind in ("paragraph", "heading", "text") and loc.page_number is not None:
                page_texts.setdefault(loc.page_number, []).append(item.text)
            if item.kind == "heading" and loc.section:
                section_texts.setdefault(loc.section, [])
            elif item.kind == "paragraph" and loc.section:
                section_texts.setdefault(loc.section, []).append(item.text)
            if item.kind == "table" or item.kind == "sheet_row":
                doc.tables.append(
                    DocumentTable(
                        page_number=loc.page_number,
                        sheet_name=loc.sheet_name,
                        name=None,
                        content={"rows": [item.text]},
                    )
                )
        for pnum in sorted(page_texts):
            doc.pages.append(DocumentPage(page_number=pnum, text="\n".join(page_texts[pnum])))
        for title, texts in section_texts.items():
            doc.sections.append(DocumentSection(title=title, text="\n".join(texts)))

        doc.page_count = norm.metadata.page_count
        doc.sheet_count = norm.metadata.sheet_count
        doc.mime = norm.metadata.mime
        doc.size = norm.metadata.size

        # Chunk + embed
        from packages.retrieval import make_chunks

        embedder = get_embedding_provider()
        store = get_vector_store(settings.database_url)
        chunks = make_chunks(norm.items, doc.id, doc.original_filename)
        for ch in chunks:
            row = DocumentChunk(
                document_id=doc.id,
                workspace_id=doc.workspace_id,
                page_number=ch.page_number,
                sheet_name=ch.sheet_name,
                section=ch.section,
                text=ch.text,
            )
            db.add(row)
            db.flush()
            vec = embedder.embed([ch.text])[0]
            store.add(db, doc.workspace_id, doc.id, row.id, vec, ch.text)

        # Summary + entities
        llm = get_llm_provider()
        chunk_dicts = [
            {
                "text": c.text,
                "filename": doc.original_filename,
                "page_number": c.page_number,
                "sheet_name": c.sheet_name,
                "section": c.section,
                "score": 0.0,
            }
            for c in chunks
        ]
        doc.ai_summary = llm.summarize(chunk_dicts)
        doc.entities = _extract_entities(chunks)

        doc.status = "processed"
        doc.error = None
        if job is not None:
            job.status = "processed"
            job.error = None
        db.commit()
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        doc = db.get(Document, document_id)
        if doc is not None:
            doc.status = "failed"
            doc.error = str(exc)[:2000]
        if job is not None:
            job = db.get(ProcessingJob, job.id)
            if job is not None:
                job.status = "failed"
                job.error = str(exc)[:2000]
        db.commit()


def _extract_entities(chunks) -> dict:
    """Cheap regex entity extraction (emails, dates, amounts)."""
    import re

    text = "\n".join(c.text for c in chunks)
    return {
        "emails": sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)))[:20],
        "dates": sorted(set(re.findall(r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}", text)))[:20],
        "amounts": sorted(set(re.findall(r"[$€£]\s?\d[\d,.]*", text)))[:20],
    }


def start_processing(db: Session, document_id: int) -> None:
    """Dispatch according to EXECUTION_MODE."""
    if settings.execution_mode == "celery":
        from app.workers.celery_app import process_document_task

        process_document_task.delay(document_id)
        return
    # inline: run synchronously (BackgroundTasks callers pass a fresh session)
    process_document(db, document_id)
