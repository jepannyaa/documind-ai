"""Compare + stats routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.models import Comparison, Document, User, get_db
from app.schemas import CompareRequest, RecentItem, StatsOut
from app.security import get_current_user, get_document_checked, require_workspace_member

router = APIRouter(tags=["compare", "stats"])


@router.post("/api/workspaces/{workspace_id}/compare")
def compare_documents(
    workspace_id: int,
    payload: CompareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    require_workspace_member(workspace_id, user, db)
    doc_a = get_document_checked(payload.document_id_a, user, db)
    doc_b = get_document_checked(payload.document_id_b, user, db)
    if doc_a.workspace_id != workspace_id or doc_b.workspace_id != workspace_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Documents must belong to the workspace")
    if doc_a.status != "processed" or doc_b.status != "processed":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Both documents must be processed")

    def text_of(doc: Document) -> str:
        parts = [p.text for p in sorted(doc.pages, key=lambda p: p.page_number)]
        if not parts:
            parts = [s.text for s in doc.sections]
        return "\n".join(x for x in parts if x)

    from packages.comparison import compare_documents

    result = compare_documents(text_of(doc_a), text_of(doc_b))
    db.add(
        Comparison(
            workspace_id=workspace_id,
            document_id_a=doc_a.id,
            document_id_b=doc_b.id,
            result=result,
        )
    )
    db.commit()
    return result


@router.get("/api/workspaces/{workspace_id}/stats", response_model=StatsOut)
def stats(
    workspace_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StatsOut:
    require_workspace_member(workspace_id, user, db)
    docs = db.query(Document).filter(Document.workspace_id == workspace_id).all()
    total = len(docs)
    processed = sum(1 for d in docs if d.status == "processed")
    processing = sum(1 for d in docs if d.status in ("pending", "processing"))
    failed = sum(1 for d in docs if d.status == "failed")
    storage_bytes = sum(d.size for d in docs)
    recent = [
        RecentItem(
            document_id=d.id,
            filename=d.original_filename,
            status=d.status,
            created_at=d.created_at.isoformat(),
        )
        for d in sorted(docs, key=lambda x: x.created_at, reverse=True)[:5]
    ]
    return StatsOut(
        total=total,
        processed=processed,
        processing=processing,
        failed=failed,
        storage_bytes=storage_bytes,
        recent=recent,
    )
