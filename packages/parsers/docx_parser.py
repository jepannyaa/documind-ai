"""DOCX parser via python-docx: headings -> sections, paragraphs, tables."""

from __future__ import annotations

import io

import docx  # type: ignore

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


def parse_docx(filename: str, data: bytes) -> NormalizedDocument:
    d = docx.Document(io.BytesIO(data))
    items: list[Block] = []
    current_section: str | None = None

    def walk_table(table) -> None:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                items.append(
                    Block(kind=KIND_TABLE, text=" | ".join(cells), location=Location(section=current_section))
                )

    body = d.element.body
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            para = Paragraph(child, d)
            style = para.style.name if para.style is not None else ""
            text = para.text.strip()
            if not text:
                continue
            if style.startswith("Heading") or style == "Title":
                current_section = text
                items.append(Block(kind=KIND_HEADING, text=text, location=Location(section=text)))
            else:
                items.append(Block(kind=KIND_PARAGRAPH, text=text, location=Location(section=current_section)))
        elif child.tag.endswith("}tbl"):
            walk_table(Table(child, d))

    return NormalizedDocument(
        metadata=Metadata(
            filename=filename,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            size=len(data),
            sha256=sha256_bytes(data),
            page_count=None,
        ),
        items=items,
    )
