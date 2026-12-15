"""VectorStore protocol with PgVectorStore (pgvector, for postgres) and
LocalVectorStore fallback (JSON blob embedding, cosine via numpy).
Chosen automatically based on DATABASE_URL scheme."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.orm import Session

from packages.embeddings import cosine


@dataclass
class ChunkHit:
    chunk_id: int
    document_id: int
    score: float


class VectorStore(Protocol):
    def add(self, session: Session, workspace_id: int, document_id: int, chunk_id: int, embedding: list[float], text: str) -> None:
        ...

    def delete_for_document(self, session: Session, document_id: int) -> None:
        ...

    def search(self, session: Session, workspace_id: int, query_embedding: list[float], top_k: int) -> list[ChunkHit]:
        ...


class LocalVectorStore:
    """Stores embeddings as JSON blobs in the embeddings table; cosine via numpy."""

    def add(self, session: Session, workspace_id: int, document_id: int, chunk_id: int, embedding: list[float], text: str) -> None:
        from app.models import EmbeddingRow

        row = session.get(EmbeddingRow, chunk_id)
        if row is None:
            row = EmbeddingRow(id=chunk_id, workspace_id=workspace_id, document_id=document_id)
            session.add(row)
        row.embedding_json = json.dumps(embedding)
        row.text = text

    def delete_for_document(self, session: Session, document_id: int) -> None:
        from app.models import EmbeddingRow

        session.query(EmbeddingRow).filter(EmbeddingRow.document_id == document_id).delete()

    def search(self, session: Session, workspace_id: int, query_embedding: list[float], top_k: int) -> list[ChunkHit]:
        from app.models import EmbeddingRow

        rows = session.query(EmbeddingRow).filter(EmbeddingRow.workspace_id == workspace_id).all()
        hits = [
            ChunkHit(chunk_id=r.id, document_id=r.document_id, score=cosine(json.loads(r.embedding_json), query_embedding))
            for r in rows
            if r.embedding_json
        ]
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]


class PgVectorStore:
    """pgvector-backed store; used only when DATABASE_URL is postgres."""

    def __init__(self) -> None:
        from sqlalchemy import text as sql_text
        self._ddl = sql_text("CREATE EXTENSION IF NOT EXISTS vector")

    def add(self, session: Session, workspace_id: int, document_id: int, chunk_id: int, embedding: list[float], text: str) -> None:
        from sqlalchemy import text as sql_text

        session.execute(
            sql_text(
                "INSERT INTO pgvector_embeddings (chunk_id, workspace_id, document_id, embedding, text) "
                "VALUES (:c, :w, :d, :e, :t) "
                "ON CONFLICT (chunk_id) DO UPDATE SET embedding = :e, text = :t"
            ),
            {"c": chunk_id, "w": workspace_id, "d": document_id, "e": embedding, "t": text},
        )

    def delete_for_document(self, session: Session, document_id: int) -> None:
        from sqlalchemy import text as sql_text

        session.execute(sql_text("DELETE FROM pgvector_embeddings WHERE document_id = :d"), {"d": document_id})

    def search(self, session: Session, workspace_id: int, query_embedding: list[float], top_k: int) -> list[ChunkHit]:
        from sqlalchemy import text as sql_text

        rows = session.execute(
            sql_text(
                "SELECT chunk_id, document_id, 1 - (embedding <=> CAST(:q AS vector)) AS score "
                "FROM pgvector_embeddings WHERE workspace_id = :w "
                "ORDER BY embedding <=> CAST(:q AS vector) LIMIT :k"
            ),
            {"q": query_embedding, "w": workspace_id, "k": top_k},
        ).all()
        return [ChunkHit(chunk_id=r.chunk_id, document_id=r.document_id, score=float(r.score)) for r in rows]


def get_vector_store(database_url: str) -> VectorStore:
    if database_url.startswith("postgres"):
        return PgVectorStore()
    return LocalVectorStore()
