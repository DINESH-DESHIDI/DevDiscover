"""Live integration tests for Weaviate Cloud and local SentenceTransformer embeddings."""

from datetime import datetime, timezone
import math
import pytest

from app.services.embedding_service import EXPECTED_EMBEDDING_DIM, EmbeddingService
from app.services.weaviate_service import (
    ALL_COLLECTIONS,
    COLLECTION_PROBLEM_CHALLENGE,
    WeaviateService,
)


@pytest.fixture(scope="module")
def embedding_svc() -> EmbeddingService:
    return EmbeddingService()


def test_embedding_dimension_normalization_and_cache(embedding_svc: EmbeddingService):
    v1 = embedding_svc.embed_passage("Build a Python FastAPI distributed cache.")
    v2 = embedding_svc.embed_passage("Build a Python FastAPI distributed cache.")
    assert len(v1) == EXPECTED_EMBEDDING_DIM
    assert v1 == v2
    assert math.isclose(math.sqrt(sum(x * x for x in v1)), 1.0, rel_tol=1e-4)


def test_weaviate_live_crud_dedup_and_semantic_search(embedding_svc: EmbeddingService):
    svc = WeaviateService()
    if not svc.is_configured:
        pytest.skip("WEAVIATE_URL / WEAVIATE_API_KEY not configured")

    svc.connect()
    try:
        status_map = svc.ensure_collections()
        assert all(status_map[c] for c in ALL_COLLECTIONS)

        now = datetime.now(timezone.utc).isoformat()
        h = "live_test_weaviate_e5_001"
        vec = embedding_svc.embed_passage("Distributed rate limiter in Python and FastAPI")
        obj_id, created = svc.insert_record(
            COLLECTION_PROBLEM_CHALLENGE,
            properties={
                "title": "Live Test: FastAPI Rate Limiter",
                "original_problem_description": "Rate limiting APIs cleanly",
                "generated_problem_statement": "Build a token bucket rate limiter in FastAPI.",
                "domain": "Backend Development",
                "technologies": ["Python", "FastAPI"],
                "difficulty": "Intermediate",
                "expected_functionality": ["Enforce per-IP limits"],
                "suggested_stack": ["FastAPI"],
                "required_skills": ["Python"],
                "implementation_direction": ["Implement middleware"],
                "source_platform": "test",
                "source_url": "https://example.com/live-test",
                "source_created_at": now,
                "discovered_at": now,
                "generated_at": now,
                "content_hash": h,
            },
            vector=vec,
            unique_key=h,
        )
        assert created is True

        try:
            dup_id, dup_created = svc.insert_record(
                COLLECTION_PROBLEM_CHALLENGE,
                properties={"content_hash": h, "title": "Duplicate"},
                vector=vec,
                unique_key=h,
            )
            assert dup_id == obj_id
            assert dup_created is False

            qvec = embedding_svc.embed_query("Python FastAPI rate limiting")
            results = svc.semantic_search(COLLECTION_PROBLEM_CHALLENGE, qvec, limit=5)
            assert any(r["id"] == obj_id for r in results)
        finally:
            assert svc.delete_record(COLLECTION_PROBLEM_CHALLENGE, obj_id) is True
    finally:
        svc.close()
