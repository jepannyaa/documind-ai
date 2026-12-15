"""Retrieval + QA service: chunks normalized docs, embeds, searches, answers."""

from __future__ import annotations

from dataclasses import dataclass

from packages.embeddings import get_embedding_provider
from packages.llm import get_llm_provider


@dataclass
class Chunk:
    chunk_id: int
    document_id: int
    filename: str
    page_number: int | None
    sheet_name: str | None
    section: str | None
    text: str


def make_chunks(items: list, document_id: int, filename: str, max_chars: int = 800) -> list[Chunk]:
    """Group normalized blocks into chunks of ~max_chars."""
    chunks: list[Chunk] = []
    buf: list[str] = []
    buf_loc = [None, None, None]  # page, sheet, section
    cid = 0

    def flush() -> None:
        nonlocal cid
        text = "\n".join(buf).strip()
        if text:
            chunks.append(
                Chunk(
                    chunk_id=cid,
                    document_id=document_id,
                    filename=filename,
                    page_number=buf_loc[0],
                    sheet_name=buf_loc[1],
                    section=buf_loc[2],
                    text=text,
                )
            )
            cid += 1
        buf.clear()

    for item in items:
        loc = item.location
        cur = (loc.page_number, loc.sheet_name, loc.section)
        if buf and (cur != tuple(buf_loc) or sum(len(b) for b in buf) > max_chars):
            flush()
        if cur != tuple(buf_loc) or not buf:
            buf_loc = [loc.page_number, loc.sheet_name, loc.section]
        buf.append(item.text)
    flush()
    return chunks


class RetrievalQA:
    def __init__(self, embedder=None, llm=None) -> None:
        self.embedder = embedder or get_embedding_provider()
        self.llm = llm or get_llm_provider()

    def answer_question(self, question: str, chunks: list[dict], top_k: int = 5) -> tuple[str, list[dict]]:
        """chunks: list of dicts with text/filename/page_number/sheet_name/section/score fields."""
        if not chunks:
            return "The answer is not available in the indexed documents.", []
        q_vec = self.embedder.embed([question])[0]
        chunk_texts = [c["text"] for c in chunks]
        c_vecs = self.embedder.embed(chunk_texts)
        from packages.embeddings import cosine

        scored = []
        for c, v in zip(chunks, c_vecs):
            c = dict(c)
            c["score"] = cosine(q_vec, v)
            scored.append(c)
        scored.sort(key=lambda c: -c["score"])
        top = scored[:top_k]
        return self.llm.answer(question, top)
