"""Workspace routes + document upload/list."""

from __future__ import annotations

import os

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Request, UploadFile, status
from packages.parsers import ALLOWED_EXTENSIONS
from sqlalchemy.orm import Session

from app.audit import audit
from app.config import settings
from app.models import Document, ProcessingJob, User, Workspace, WorkspaceMember, get_db
from app.schemas import DocumentOut, UploadResponse, WorkspaceCreate, WorkspaceOut
from app.security import get_current_user, require_workspace_member

router = APIRouter(prefix="/api/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceOut, status_code=201)
def create_workspace(
    payload: WorkspaceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> WorkspaceOut:
    ws = Workspace(name=payload.name, owner_id=user.id)
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(ws)
    return WorkspaceOut.model_validate(ws)


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[WorkspaceOut]:
    rows = (
        db.query(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .filter(WorkspaceMember.user_id == user.id)
        .all()
    )
    return [WorkspaceOut.model_validate(w) for w in rows]


@router.post("/{workspace_id}/documents", response_model=list[UploadResponse], status_code=201)
def upload_documents(
    workspace_id: int,
    background_tasks: BackgroundTasks,
    request: Request,
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UploadResponse]:
    require_workspace_member(workspace_id, user, db)
    if not files:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No files provided")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    responses: list[UploadResponse] = []
    ip = request.client.host if request.client else None

    for f in files:
        filename = os.path.basename(f.filename or "unnamed")
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in settings.allowlist_set or ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"File type .{ext} not allowed")
        data = f.file.read()
        from packages.parsers import sniff_magic

        if not sniff_magic(ext, data):
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"File content does not match .{ext} format")
        if len(data) > max_bytes:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"File exceeds {settings.max_upload_mb} MB limit")
        sha = __import__("hashlib").sha256(data).hexdigest()
        dup = (
            db.query(Document)
            .filter(Document.workspace_id == workspace_id, Document.sha256 == sha)
            .first()
        )
        if dup is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, f"Duplicate document: {filename}")

        storage_dir = os.environ.get("DOCUMIND_STORAGE_DIR", os.path.join(os.getcwd(), "storage"))
        os.makedirs(storage_dir, exist_ok=True)
        path = os.path.join(storage_dir, f"{sha[:16]}_{filename}")
        with open(path, "wb") as out:
            out.write(data)

        doc = Document(
            workspace_id=workspace_id,
            original_filename=filename,
            mime="application/octet-stream",
            size=len(data),
            sha256=sha,
            status="pending",
        )
        db.add(doc)
        db.flush()
        doc.file_path = path  # type: ignore[attr-defined]
        job = ProcessingJob(document_id=doc.id, status="pending")
        db.add(job)
        db.flush()
        audit(db, "document.upload", user_id=user.id, workspace_id=workspace_id, detail=filename, ip=ip)
        db.commit()
        db.refresh(doc)
        db.refresh(job)

        if settings.execution_mode == "inline":
            background_tasks.add_task(_run_processing, document_id=doc.id)
        else:
            from app.services.processing import start_processing

            start_processing(db, doc.id)
        responses.append(UploadResponse(document=DocumentOut.model_validate(doc), job_id=job.id))
    return responses


def _run_processing(document_id: int) -> None:
    """BackgroundTasks entrypoint with its own DB session."""
    from app.services.processing import process_document

    SessionLocal = __import__("app.models", fromlist=["get_session_factory"]).get_session_factory()
    db = SessionLocal()
    try:
        process_document(db, document_id)
    finally:
        db.close()


@router.get("/{workspace_id}/documents", response_model=list[DocumentOut])
def list_documents(
    workspace_id: int,
    query: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentOut]:
    require_workspace_member(workspace_id, user, db)
    q = db.query(Document).filter(Document.workspace_id == workspace_id)
    if query:
        q = q.filter(Document.original_filename.ilike(f"%{query}%"))
    if status_filter:
        q = q.filter(Document.status == status_filter)
    rows = q.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return [DocumentOut.model_validate(d) for d in rows]
