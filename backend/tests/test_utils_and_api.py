"""Unit and REST API tests (with isolated mocks where noted)."""

from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.services.weaviate_service import get_weaviate_service
from app.utils.cleaning import is_relevant_engineering_text, strip_html, truncate_text
from app.utils.deduplication import compute_content_hash, deduplicate_by_key
from app.utils.helpers import is_valid_http_url

client = TestClient(app)


def test_cleaning_and_deduplication_utils():
    assert strip_html("<p>Hello &amp; <b>world</b></p>") == "Hello & world"
    assert truncate_text("abcdefghij", max_chars=7) == "abcd..."
    assert is_relevant_engineering_text("Show HN: FastAPI rate limiter", "A distributed token bucket implementation in Python.") is True
    assert is_relevant_engineering_text("Who is hiring?", "Monthly hiring thread") is False
    assert is_valid_http_url("https://github.com/fastapi/fastapi") is True
    assert is_valid_http_url("not-a-url") is False

    h1 = compute_content_hash("hn", "https://example.com", "Title One")
    h2 = compute_content_hash("HN", "https://example.com", "title   one")
    assert h1 == h2
    assert deduplicate_by_key([{"id": "a"}, {"id": "a"}, {"id": "b"}], lambda x: x["id"]) == [
        {"id": "a"},
        {"id": "b"},
    ]


def test_health_endpoints():
    r1 = client.get("/api/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    r2 = client.get("/api/health/sources")
    assert r2.status_code == 200
    names = {s["name"] for s in r2.json()["sources"]}
    assert {"hackernews", "stackexchange", "github", "gemini"} <= names


def test_collection_trigger_is_protected():
    resp = client.post("/api/collection/run")
    assert resp.status_code in {401, 403}

    status_resp = client.get("/api/collection/status")
    assert status_resp.status_code == 200
    assert "is_running" in status_resp.json()


def test_mocked_problems_list_and_pagination():
    """Isolated REST test using a mocked WeaviateService."""
    mock_weaviate = MagicMock()
    mock_weaviate.list_records.return_value = [
        {
            "id": "mock-uuid-1",
            "title": "Mocked Rate Limiter Challenge",
            "original_problem_description": "Original desc",
            "generated_problem_statement": "Build a rate limiter",
            "domain": "Backend Development",
            "technologies": ["Python", "FastAPI"],
            "difficulty": "Intermediate",
            "source_platform": "hackernews",
            "source_url": "https://news.ycombinator.com/item?id=1",
            "source_created_at": "2026-01-01T00:00:00Z",
            "discovered_at": "2026-01-01T00:00:00Z",
            "generated_at": "2026-01-01T00:00:00Z",
            "content_hash": "abc123",
        }
    ]
    app.dependency_overrides[get_weaviate_service] = lambda: mock_weaviate
    try:
        resp = client.get("/api/problems?limit=5&offset=0")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["title"] == "Mocked Rate Limiter Challenge"
    finally:
        app.dependency_overrides.clear()
