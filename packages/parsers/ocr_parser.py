"""Image parser: OCR via pluggable OCREngine, Pillow preprocessing (grayscale + upscale)."""

from __future__ import annotations

import io

from PIL import Image, ImageOps

from packages.parsers.base import KIND_TEXT, Block, Location, Metadata, NormalizedDocument, sha256_bytes


def preprocess_image(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img = ImageOps.grayscale(img)
    w, h = img.size
    if w < 800:
        scale = 800 / max(w, 1)
        img = img.resize((int(w * scale), int(h * scale)))
    return img


def parse_image(filename: str, data: bytes, ocr_engine=None) -> NormalizedDocument:
    from packages.ocr import get_ocr_engine

    engine = ocr_engine or get_ocr_engine()
    img = preprocess_image(data)
    results = engine.recognize(img)  # list of (text, confidence)
    items = [
        Block(kind=KIND_TEXT, text=text, location=Location(page_number=1))
        for text, _conf in results
        if text.strip()
    ]
    return NormalizedDocument(
        metadata=Metadata(
            filename=filename,
            mime=f"image/{filename.rsplit('.', 1)[-1].lower()}",
            size=len(data),
            sha256=sha256_bytes(data),
            page_count=1,
        ),
        items=items,
    )
