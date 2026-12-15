"""PDF parser via pymupdf (fitz), per-page blocks."""

from __future__ import annotations

import fitz  # type: ignore

from packages.parsers.base import (
    KIND_HEADING,
    KIND_PARAGRAPH,
    KIND_TABLE,
    Block,
    Location,
    Metadata,
    NormalizedDocument,
    sha256_bytes,
)


def parse_pdf(filename: str, data: bytes) -> NormalizedDocument:
    doc = fitz.open(stream=data, filetype="pdf")
    items: list[Block] = []
    for page in doc:
        page_number = page.number + 1
        blocks = page.get_text("blocks") or []
        for x0, y0, x1, y1, text, block_no, block_type in blocks:
            text = text.strip()
            if not text:
                continue
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            for ln in lines:
                # Heuristic: short uppercase-ish line looks like a heading
                kind = KIND_HEADING if len(ln) < 80 and ln.isupper() else KIND_PARAGRAPH
                items.append(Block(kind=kind, text=ln, location=Location(page_number=page_number)))
        for tbl in page.find_tables():
            for row in tbl.extract():
                cells = [c.strip() if c else "" for c in row]
                if any(cells):
                    items.append(
                        Block(kind=KIND_TABLE, text=" | ".join(cells), location=Location(page_number=page_number))
                    )
    meta = Metadata(
        filename=filename,
        mime="application/pdf",
        size=len(data),
        sha256=sha256_bytes(data),
        page_count=doc.page_count,
    )
    doc.close()
    return NormalizedDocument(metadata=meta, items=items)
