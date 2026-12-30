"""Local embedding service using Sentence Transformers (intfloat/multilingual-e5-small)."""

from __future__ import annotations

import hashlib
import math
from typing import TYPE_CHECKING, Optional

from app.config import Settings, get_logger, get_settings

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = get_logger(__name__)

EXPECTED_EMBEDDING_DIM = 384


class EmbeddingService:
    """Generates normalized local embeddings with E5 passage/query prefixes and caching."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self.model_name = self.settings.embedding_model
        self._model: Optional[SentenceTransformer] = None
        self._cache: dict[str, list[float]] = {}
        self._max_cache_size = 2048

    def load_model(self) -> SentenceTransformer:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", self.model_name)
            self._model = SentenceTransformer(self.model_name)
        return self._model

    @property
    def dimension(self) -> int:
        model = self.load_model()
        getter = getattr(model, "get_embedding_dimension", None) or model.get_sentence_embedding_dimension
        dim = getter()
        return int(dim) if dim is not None else EXPECTED_EMBEDDING_DIM

    @staticmethod
    def _normalize(vec: list[float]) -> list[float]:
        norm = math.sqrt(sum(x * x for x in vec))
        return vec if norm == 0.0 else [x / norm for x in vec]

    def validate_vector(self, vector: list[float]) -> None:
        expected = self.dimension
        if len(vector) != expected:
            raise ValueError(f"Expected {expected}-dim vector, got {len(vector)}.")

    def _encode(self, prefixed_text: str) -> list[float]:
        key = hashlib.sha256(prefixed_text.encode("utf-8")).hexdigest()
        if key in self._cache:
            return self._cache[key]

        model = self.load_model()
        raw = model.encode(prefixed_text, normalize_embeddings=True)
        vec = self._normalize([float(x) for x in raw.tolist()])
        self.validate_vector(vec)

        if len(self._cache) >= self._max_cache_size:
            oldest = next(iter(self._cache))
            del self._cache[oldest]
        self._cache[key] = vec
        return vec

    def embed_passage(self, text: str) -> list[float]:
        """Embed a document using the E5 'passage: ' prefix."""
        return self._encode(f"passage: {' '.join(text.split())}")

    def embed_query(self, query: str) -> list[float]:
        """Embed a search query using the E5 'query: ' prefix."""
        return self._encode(f"query: {' '.join(query.split())}")


_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
