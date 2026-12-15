"""OCR engine abstraction. Default: Tesseract via pytesseract."""

from __future__ import annotations

import os
from typing import Protocol

import pytesseract  # type: ignore
from PIL import Image


class OCREngine(Protocol):
    def recognize(self, image: Image.Image) -> list[tuple[str, float]]:
        """Return list of (text, confidence) blocks."""
        ...


class TesseractOCR:
    def __init__(self, languages: str | None = None) -> None:
        self.languages = languages or os.environ.get("OCR_LANGUAGES", "eng+ind")

    def recognize(self, image: Image.Image) -> list[tuple[str, float]]:
        data = pytesseract.image_to_data(image, lang=self.languages, output_type=pytesseract.Output.DICT)
        results: list[tuple[str, float]] = []
        n = len(data["text"])
        i = 0
        while i < n:
            line_num = data["line_num"][i]
            block_num = data["block_num"][i]
            words: list[str] = []
            confs: list[float] = []
            j = i
            while j < n and data["block_num"][j] == block_num and data["line_num"][j] == line_num:
                w = data["text"][j].strip()
                if w:
                    words.append(w)
                    try:
                        confs.append(float(data["conf"][j]))
                    except (ValueError, TypeError):
                        confs.append(0.0)
                j += 1
            if words:
                results.append((" ".join(words), sum(confs) / len(confs) if confs else 0.0))
            i = j
        return results


_engine: OCREngine | None = None


def get_ocr_engine() -> OCREngine:
    global _engine
    if _engine is None:
        _engine = TesseractOCR()
    return _engine


def set_ocr_engine(engine: OCREngine) -> None:
    global _engine
    _engine = engine
