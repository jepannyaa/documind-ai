"""DocuMind engine packages: parsing, OCR, embeddings, retrieval, QA, extraction, comparison."""

from packages.parsers import parse_file
from packages.parsers.base import Block, Location, NormalizedDocument

__all__ = ["Block", "Location", "NormalizedDocument", "parse_file"]
