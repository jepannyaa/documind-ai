"""Search + conversation QA routes (workspace-scoped)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.models import Conversation, ConversationDocument, Document, DocumentChunk, Message, User, get_db
from app.schemas import (
    AnswerResponse,
    ConversationCreate,
    ConversationDetail,
    ConversationOut,
    MessageOut,
    QuestionRequest,
    SearchHit,
    SearchRequest,
    SearchResponse,
    SourceOut,
)
from app.security import get_current_user, get_document_checked, require_workspace_member

router = APIRouter(tags=["search", "conversations"])


@router.post("/api/workspaces/{workspace_id}/search", response_model=SearchResponse)
def search(
    workspace_id: int,
    payload: SearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SearchResponse:
    require_workspace_member(workspace_id, user, db)
    if payload.mode not in ("semantic", "keyword", "hybrid"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "mode must be semantic, keyword or hybrid")
    chunks = db.query(DocumentChunk).filter(DocumentChunk.workspace_id == workspace_id).all()

    scores: dict[int, float] = {}
    if payload.mode in ("semantic", "hybrid"):
        from packages.embeddings import cosine, get_embedding_provider

        embedder = get_embedding_provider()
        q_vec = embedder.embed([payload.query])[0]
        for c in chunks:
            emb_row = __import__("app.models", fromlist=["EmbeddingRow"]).EmbeddingRow
            row = db.get(emb_row, c.id)
            if row is not None and row.embedding_json:
                import json as _json

                scores[c.id] = cosine(_json.loads(row.embedding_json), q_vec)
    if payload.mode in ("keyword", "hybrid"):
        tokens = [t.lower() for t in payload.query.split() if t]
        for c in chunks:
            low = c.text.lower()
            kw = sum(1 for t in tokens if t in low) / (len(tokens) or 1)
            scores[c.id] = scores.get(c.id, 0.0) * (0.5 if payload.mode == "hybrid" else 0) + kw * (
                0.5 if payload.mode == "hybrid" else 1
            )

    ordered = sorted(chunks, key=lambda c: -scores.get(c.id, 0.0))[: max(payload.top_k, 1)]
    doc_ids = {d.id: d for d in db.query(Document).filter(Document.workspace_id == workspace_id).all()}
    results = []
    for c in ordered:
        d = doc_ids.get(c.document_id)
        if d is None:
            continue
        results.append(
            SearchHit(
                chunk_id=c.id,
                document_id=c.document_id,
                filename=d.original_filename,
                page_number=c.page_number,
                sheet_name=c.sheet_name,
                section=c.section,
                text=c.text,
                score=round(scores.get(c.id, 0.0), 4),
            )
        )
    return SearchResponse(results=results)


@router.post("/api/workspaces/{workspace_id}/conversations", response_model=ConversationOut, status_code=201)
def create_conversation(
    workspace_id: int,
    payload: ConversationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationOut:
    require_workspace_member(workspace_id, user, db)
    conv = Conversation(workspace_id=workspace_id, title=payload.title)
    db.add(conv)
    db.flush()
    for did in payload.document_ids:
        get_document_checked(did, user, db)  # ensures membership + existence
        db.add(ConversationDocument(conversation_id=conv.id, document_id=did))
    db.commit()
    db.refresh(conv)
    return ConversationOut.model_validate(conv)


def _conversation_checked(conversation_id: int, user: User, db: Session) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    require_workspace_member(conv.workspace_id, user, db)
    return conv


@router.get("/api/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ConversationDetail:
    conv = _conversation_checked(conversation_id, user, db)
    return ConversationDetail(
        id=conv.id,
        workspace_id=conv.workspace_id,
        title=conv.title,
        document_ids=[l.document_id for l in conv.document_links],
        messages=[MessageOut.model_validate(m) for m in conv.messages],
    )


@router.post("/api/conversations/{conversation_id}/messages", response_model=AnswerResponse)
def post_message(
    conversation_id: int,
    payload: QuestionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnswerResponse:
    conv = _conversation_checked(conversation_id, user, db)
    doc_ids = [l.document_id for l in conv.document_links]
    if doc_ids:
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id.in_(doc_ids)).all()
    else:
        chunks = db.query(DocumentChunk).filter(DocumentChunk.workspace_id == conv.workspace_id).all()

    chunk_dicts = [
        {
            "document_id": c.document_id,
            "filename": "",
            "page_number": c.page_number,
            "sheet_name": c.sheet_name,
            "section": c.section,
            "text": c.text,
            "score": 0.0,
        }
        for c in chunks
    ]
    from packages.retrieval import RetrievalQA

    qa = RetrievalQA()
    answer, used = qa.answer_question(payload.question, chunk_dicts)

    doc_map = {
        d.id: d
        for d in db.query(Document).filter(Document.workspace_id == conv.workspace_id).all()
    }
    sources = []
    for u in used:
        d = doc_map.get(u.get("document_id"))
        sources.append(
            SourceOut(
                document_id=u["document_id"],
                filename=(d.original_filename if d else u.get("filename", "")),
                page_number=u.get("page_number"),
                sheet_name=u.get("sheet_name"),
                section=u.get("section"),
                excerpt=u.get("text", "")[:300],
            )
        )
    db.add(Message(conversation_id=conv.id, role="user", content=payload.question))
    db.add(
        Message(
            conversation_id=conv.id,
            role="assistant",
            content=answer,
            sources={"sources": [s.model_dump() for s in sources]},
        )
    )
    db.commit()
    return AnswerResponse(answer=answer, sources=sources)
