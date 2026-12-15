"""Embedding provider abstraction.

- 'local' (default): deterministic hashing-based embedder, no network.
- 'openai_compatible': POST {base_url}/embeddings with Bearer key.
"""

from __future__ import annotations

import hashlib
import math
import os
from typing import Protocol

import numpy as np


class EmbeddingProvider(Protocol):
    dimension: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        ...


class LocalHashEmbedder:
    """Deterministic bag-of-hashed-tokens embedder. No network, stable across runs."""

    def __init__(self, dimension: int = 128) -> None:
        self.dimension = dimension

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def _embed_one(self, text: str) -> list[float]:
        vec = np.zeros(self.dimension, dtype=np.float32)
        tokens = text.lower().split()
        for token in tokens:
            digest = hashlib.md5(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


class OpenAICompatibleEmbedder:
    def __init__(self, base_url: str, api_key: str, model: str = "text-embedding-3-small") -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.dimension = -1  # learned on first call

    def embed(self, texts: list[str]) -> list[list[float]]:
        import httpx

        resp = httpx.post(
            f"{self.base_url}/embeddings",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "input": texts},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        vectors = [item["embedding"] for item in data["data"]]
        if self.dimension < 0:
            self.dimension = len(vectors[0])
        return vectors


def get_embedding_provider(settings: object | None = None) -> EmbeddingProvider:
    provider = os.environ.get("EMBEDDING_PROVIDER", "local")
    if provider == "openai_compatible":
        base_url = os.environ.get("EMBEDDING_BASE_URL", "")
        api_key = os.environ.get("EMBEDDING_API_KEY", "")
        if not base_url or not api_key:
            raise ValueError("EMBEDDING_BASE_URL and EMBEDDING_API_KEY required for openai_compatible embeddings")
        return OpenAICompatibleEmbedder(base_url, api_key, os.environ.get("EMBEDDING_MODEL", "text-embedding-3-small"))
    return LocalHashEmbedder()


def cosine(a: list[float], b: list[float]) -> float:
    va, vb = np.asarray(a, dtype=np.float32), np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return 0.0
    return float(np.dot(va, vb) / denom) if not math.isnan(denom) else 0.0
