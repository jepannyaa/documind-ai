"""Common normalized document dataclasses shared by all parsers."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

# Block kinds
KIND_PARAGRAPH = "paragraph"
KIND_HEADING = "heading"
KIND_TABLE = "table"
KIND_SHEET_ROW = "sheet_row"
KIND_TEXT = "text"


@dataclass
class Location:
    """Where a block came from. One of page_number / (sheet_name, row) / section."""

    page_number: int | None = None
    sheet_name: str | None = None
    row: int | None = None
    section: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        if self.page_number is not None:
            out["page_number"] = self.page_number
        if self.sheet_name is not None:
            out["sheet_name"] = self.sheet_name
        if self.row is not None:
            out["row"] = self.row
        if self.section is not None:
            out["section"] = self.section
        return out


@dataclass
class Block:
    kind: str
    text: str
    location: Location = field(default_factory=Location)


@dataclass
class Metadata:
    filename: str
    mime: str
    size: int
    sha256: str
    page_count: int | None = None
    sheet_count: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "filename": self.filename,
            "mime": self.mime,
            "size": self.size,
            "sha256": self.sha256,
            "page_count": self.page_count,
            "sheet_count": self.sheet_count,
        }


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class NormalizedDocument:
    metadata: Metadata
    items: list[Block]

    def full_text(self) -> str:
        return "\n".join(b.text for b in self.items if b.text)
