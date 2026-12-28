"""RAG service combining local embeddings, Weaviate retrieval, and grounded Gemini responses."""

from __future__ import annotations

from typing import Any, Optional

from app.services.embedding_service import EmbeddingService, get_embedding_service
from app.services.gemini_service import GeminiService, get_gemini_service
from app.services.weaviate_service import (
    COLLECTION_PROBLEM_CHALLENGE,
    WeaviateService,
    get_weaviate_service,
)


class RAGService:
    """Retrieves relevant records from Weaviate and builds grounded Gemini explanations."""

    def __init__(
        self,
        weaviate_service: Optional[WeaviateService] = None,
        embedding_service: Optional[EmbeddingService] = None,
        gemini_service: Optional[GeminiService] = None,
    ) -> None:
        self.weaviate = weaviate_service or get_weaviate_service()
        self.embeddings = embedding_service or get_embedding_service()
        self.gemini = gemini_service or get_gemini_service()

    def retrieve_similar(
        self, record_type: str, query_text: str, limit: int = 5
    ) -> list[dict[str, Any]]:
        """Embed a query and retrieve top-k semantically similar records from Weaviate."""
        query_vec = self.embeddings.embed_query(query_text)
        return self.weaviate.semantic_search(
            record_type=record_type,
            query_vector=query_vec,
            limit=limit,
        )

    def find_similar_problems_with_explanation(
        self, problem_id: str, limit: int = 4
    ) -> tuple[list[dict[str, Any]], Optional[str]]:
        """Find similar problems for a stored problem and optionally generate a grounded comparison."""
        target = self.weaviate.get_by_id(COLLECTION_PROBLEM_CHALLENGE, problem_id)
        if target is None:
            return [], None

        query_text = f"{target.get('title', '')}. {target.get('generated_problem_statement', '')}"
        candidates = self.retrieve_similar(
            COLLECTION_PROBLEM_CHALLENGE, query_text=query_text, limit=limit + 1
        )
        similar = [item for item in candidates if item["id"] != problem_id][:limit]

        grounded_comparison: Optional[str] = None
        if similar and self.gemini.is_configured:
            try:
                grounded_comparison = self.gemini.generate_grounded_rag_answer(
                    query=f"Compare '{target.get('title')}' with these similar engineering problems.",
                    evidence_items=similar,
                )
            except Exception:
                grounded_comparison = None

        return similar, grounded_comparison


_rag_service: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
