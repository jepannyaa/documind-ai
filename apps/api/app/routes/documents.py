"""Document detail/text/reprocess/delete/extract/export routes."""

from __future__ import annotations

import csv
import io
import json

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response
from sqlalchemy.orm import Session

from app.audit import audit
from app.models import Document, ExtractionResult, ProcessingJob, User, get_db
from app.schemas import DocumentDetail, ExtractRequest
from app.security import get_current_user, get_document_checked
from app.services.processing import process_document

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _detail(doc: Document) -> DocumentDetail:
    pages = [{"page_number": p.page_number, "text": p.text} for p in doc.pages]
    sections = [{"title": s.title, "text": s.text} for s in doc.sections]
    tables = [
        {
            "page_number": t.page_number,
            "sheet_name": t.sheet_name,
            "name": t.name,
            "content": t.content,
        }
        for t in doc.tables
    ]
    sheets: dict[str, list[dict]] = {}
    for t in doc.tables:
        if t.sheet_name:
            sheets.setdefault(t.sheet_name, []).append({"row": None, "content": t.content})
    return DocumentDetail(
        id=doc.id,
        workspace_id=doc.workspace_id,
        original_filename=doc.original_filename,
        mime=doc.mime,
        size=doc.size,
        sha256=doc.sha256,
        status=doc.status,
        error=doc.error,
        metadata={
            "filename": doc.original_filename,
            "mime": doc.mime,
            "size": doc.size,
            "sha256": doc.sha256,
            "page_count": doc.page_count,
            "sheet_count": doc.sheet_count,
        },
        pages=pages,
        sections=sections,
        tables=tables,
        sheets=[{"sheet_name": k, "rows": v} for k, v in sheets.items()],
        ai_summary=doc.ai_summary,
        entities=doc.entities,
    )


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DocumentDetail:
    doc = get_document_checked(document_id, user, db)
    return _detail(doc)


@router.get("/{document_id}/text")
def get_document_text(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    doc = get_document_checked(document_id, user, db)
    parts = [p.text for p in sorted(doc.pages, key=lambda p: p.page_number)]
    if not parts and doc.sections:
        parts = [s.text for s in doc.sections]
    if not parts:
        parts = [t.content.get("rows", [""]) if isinstance(t.content, dict) else str(t.content) for t in doc.tables]
    return {"document_id": doc.id, "filename": doc.original_filename, "text": "\n\n".join(x for x in parts if x)}


@router.post("/{document_id}/reprocess", response_model=DocumentDetail)
def reprocess(
    document_id: int,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentDetail:
    doc = get_document_checked(document_id, user, db)
    job = ProcessingJob(document_id=doc.id, status="pending")
    db.add(job)
    audit(db, "document.reprocess", user_id=user.id, workspace_id=doc.workspace_id, detail=doc.original_filename)
    db.commit()
    background_tasks.add_task(_bg_process, doc.id)
    db.refresh(doc)
    return _detail(doc)


def _bg_process(document_id: int) -> None:
    SessionLocal = __import__("app.models", fromlist=["get_session_factory"]).get_session_factory()
    db = SessionLocal()
    try:
        process_document(db, document_id)
    finally:
        db.close()


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    doc = get_document_checked(document_id, user, db)
    audit(db, "document.delete", user_id=user.id, workspace_id=doc.workspace_id, detail=doc.original_filename)
    db.delete(doc)
    db.commit()
    return Response(status_code=204)


@router.post("/{document_id}/extract")
def extract(
    document_id: int,
    payload: ExtractRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    doc = get_document_checked(document_id, user, db)
    chunks = [
        {
            "document_id": doc.id,
            "filename": doc.original_filename,
            "page_number": c.page_number,
            "sheet_name": c.sheet_name,
            "section": c.section,
            "text": c.text,
        }
        for c in doc.chunks
    ]
    from packages.extraction import extract_fields

    fields = extract_fields([f.model_dump() for f in payload.schema], chunks)
    db.add(
        ExtractionResult(
            document_id=doc.id,
            schema_name=payload.schema[0].name if payload.schema else "",
            fields={"fields": fields},
        )
    )
    db.commit()
    return {"fields": fields}


@router.get("/{document_id}/export")
def export_document(
    document_id: int,
    format: str = Query(default="json", pattern="^(json|csv|md)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    doc = get_document_checked(document_id, user, db)
    detail = _detail(doc)
    base = doc.original_filename.rsplit(".", 1)[0]
    if format == "json":
        payload = json.dumps(detail.model_dump(), indent=2, ensure_ascii=False)
        return Response(
            content=payload,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{base}.json"'},
        )
    if format == "md":
        lines = [f"# {doc.original_filename}", "", f"**Status:** {doc.status}", ""]
        if detail.ai_summary:
            lines += ["## Summary", detail.ai_summary, ""]
        for s in detail.sections:
            lines += [f"## {s['title']}", s["text"], ""]
        for p in detail.pages:
            lines += [f"## Page {p['page_number']}", p["text"], ""]
        for t in detail.tables:
            head = t.get("sheet_name") or (f"Page {t['page_number']}" if t.get("page_number") else "Table")
            lines += [f"## Table ({head})"]
            for row in (t.get("content") or {}).get("rows", []):
                lines.append(f"- {row}")
            lines.append("")
        body = "\n".join(lines)
        return Response(
            content=body,
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{base}.md"'},
        )
    # csv: one row per block
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["type", "location", "text"])
    for p in detail.pages:
        writer.writerow(["page", f"page {p['page_number']}", p["text"]])
    for s in detail.sections:
        writer.writerow(["section", s["title"], s["text"]])
    for t in detail.tables:
        for row in (t.get("content") or {}).get("rows", []):
            writer.writerow(["table", t.get("sheet_name") or t.get("page_number") or "", row])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{base}.csv"'},
    )
