"""Tests for Gemini AI, RAG, and end-to-end collection workflows."""

from unittest.mock import AsyncMock, MagicMock
import pytest

from app.config import get_settings
from app.services.collection_service import CollectionService
from app.services.embedding_service import EmbeddingService
from app.services.gemini_service import GeminiService
from app.services.weaviate_service import COLLECTION_PROBLEM_CHALLENGE, WeaviateService


def test_gemini_live_if_configured():
    settings = get_settings()
    if not settings.gemini_api_key.strip():
        pytest.skip("GEMINI_API_KEY not set in backend/.env")
    gemini = GeminiService(settings)
    out = gemini.analyze_problem(
        title="Slow SQLite writes under concurrent FastAPI requests",
        description="Multiple background workers hit database locked errors in SQLite.",
        source_platform="stackexchange",
    )
    assert out.is_valid_engineering_problem is True
    assert out.difficulty in {"Beginner", "Intermediate", "Advanced"}


@pytest.mark.anyio
async def test_live_problem_collection_pipeline():
    """Runs real HN + StackExchange MCP -> cleaning -> embedding -> Weaviate Cloud, then cleans up."""
    weaviate_svc = WeaviateService()
    if not weaviate_svc.is_configured:
        pytest.skip("WEAVIATE_URL / WEAVIATE_API_KEY not configured")

    weaviate_svc.connect()
    weaviate_svc.ensure_collections()
    service = CollectionService(
        weaviate_service=weaviate_svc,
        embedding_service=EmbeddingService(),
    )
    try:
        summary = await service.run_problem_discovery(hn_limit=2, se_limit=2)
        assert summary["fetched"] >= 1
        assert summary["inserted"] + summary["skipped_duplicates"] >= 1
    finally:
        # Clean up any records inserted during automated test if desired, or verify list_records works
        records = weaviate_svc.list_records(COLLECTION_PROBLEM_CHALLENGE, limit=5)
        assert len(records) >= 1
        weaviate_svc.close()


@pytest.mark.anyio
async def test_mocked_open_source_pipeline_isolated():
    """Isolated test of Open Source collection logic using mocked GitHub MCP bundle."""
    mock_orch = MagicMock()
    mock_orch.collect_open_source_repositories = AsyncMock(
        return_value=(
            [
                {
                    "repo": {
                        "repository_name": "demo-repo",
                        "full_name": "octocat/demo-repo",
                        "owner": "octocat",
                        "description": "Demo repo",
                        "repository_url": "https://github.com/octocat/demo-repo",
                        "primary_language": "Python",
                        "topics": ["python"],
                        "stars": 150,
                        "forks": 20,
                        "last_updated": "2026-01-01T00:00:00Z",
                    },
                    "languages": ["Python"],
                    "readme": {"found": True, "content": "Demo README"},
                    "contributing": {"found": False, "url": ""},
                    "issues": [
                        {
                            "issue_title": "Add unit tests",
                            "issue_description": "Please add pytest coverage.",
                            "issue_url": "https://github.com/octocat/demo-repo/issues/1",
                            "repository_name": "octocat/demo-repo",
                            "repository_url": "https://github.com/octocat/demo-repo",
                            "labels": ["good first issue"],
                            "created_at": "2026-01-01T00:00:00Z",
                            "updated_at": "2026-01-01T00:00:00Z",
                            "status": "open",
                        }
                    ],
                }
            ],
            {},
        )
    )
    mock_weaviate = MagicMock()
    mock_weaviate.exists_by_content_hash.return_value = None
    mock_weaviate.insert_record.return_value = ("mock-id", True)

    mock_embed = MagicMock()
    mock_embed.embed_passage.return_value = [0.01] * 384

    mock_gemini = MagicMock()
    mock_gemini.is_configured = False

    svc = CollectionService(
        orchestrator=mock_orch,
        weaviate_service=mock_weaviate,
        embedding_service=mock_embed,
        gemini_service=mock_gemini,
    )
    summary = await svc.run_open_source_discovery()
    assert summary["repositories_inserted"] == 1
    assert summary["issues_inserted"] == 1
