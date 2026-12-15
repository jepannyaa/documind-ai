"""Parser package: format dispatch returning NormalizedDocument."""

from __future__ import annotations

import csv
import io

from packages.parsers.base import KIND_TEXT, Block, Location, Metadata, NormalizedDocument, sha256_bytes
from packages.parsers.docx_parser import parse_docx
from packages.parsers.ocr_parser import parse_image
from packages.parsers.pdf_parser import parse_pdf
from packages.parsers.xlsx_parser import parse_xlsx

ALLOWED_EXTENSIONS = {"pdf", "docx", "xlsx", "csv", "txt", "md", "png", "jpg", "jpeg", "tif", "tiff"}

EXT_TO_MIME = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
    "txt": "text/plain",
    "md": "text/markdown",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "tif": "image/tiff",
    "tiff": "image/tiff",
}

IMAGE_EXTS = {"png", "jpg", "jpeg", "tif", "tiff"}


class UnsupportedFormatError(ValueError):
    pass


def sniff_magic(ext: str, data: bytes) -> bool:
    """Cheap magic-byte check; True means acceptable."""
    if ext == "pdf":
        return data[:5] == b"%PDF-"
    if ext == "png":
        return data[:8] == b"\x89PNG\r\n\x1a\n"
    if ext in {"jpg", "jpeg"}:
        return data[:2] == b"\xff\xd8"
    if ext in {"docx", "xlsx"}:
        return data[:2] == b"PK"
    return True  # txt/csv/md/images via OCR: no strict check


def parse_text_bytes(data: bytes, ext: str, filename: str) -> NormalizedDocument:
    if ext == "csv":
        text = data.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        items = [
            Block(kind="sheet_row", text=" | ".join(r), location=Location(section="csv", row=i + 1))
            for i, r in enumerate(rows)
            if r
        ]
        mime = "text/csv"
    else:
        text = data.decode("utf-8-sig", errors="replace")
        items = [Block(kind=KIND_TEXT, text=line, location=Location(page_number=1)) for line in text.splitlines() if line.strip()]
        mime = "text/plain"
    return NormalizedDocument(
        metadata=Metadata(filename=filename, mime=mime, size=len(data), sha256=sha256_bytes(data), page_count=1),
        items=items,
    )


def parse_file(filename: str, data: bytes, ocr_engine=None) -> NormalizedDocument:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise UnsupportedFormatError(f"Unsupported file extension: .{ext}")
    if not sniff_magic(ext, data):
        raise UnsupportedFormatError(f"File content does not match .{ext} format")
    if ext == "pdf":
        return parse_pdf(filename, data)
    if ext == "docx":
        return parse_docx(filename, data)
    if ext == "xlsx":
        return parse_xlsx(filename, data)
    if ext in IMAGE_EXTS:
        return parse_image(filename, data, ocr_engine=ocr_engine)
    return parse_text_bytes(data, ext, filename)
