"""Open Source Repositories REST endpoints.

- Default browsing (no search/filters): serves stored records from Weaviate DB + TTL cache.
- Active search or language filter: queries GitHub live via MCP tools + TTL cache.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.repository import RepositoryListResponse, RepositoryRecord
from app.services.live_search_service import LiveMCPSearchService, get_live_search_service
from app.services.weaviate_service import (
    COLLECTION_REPOSITORY,
    WeaviateService,
    get_weaviate_service,
)
from app.utils.helpers import TTLCache

router = APIRouter(prefix="/api/repositories", tags=["Open Source Repositories"])
_home_cache = TTLCache(ttl_seconds=120, max_size=32)


def _to_record(raw: dict) -> RepositoryRecord:
    return RepositoryRecord.model_validate(
        {
            "id": raw["id"],
            "repository_name": raw.get("repository_name", ""),
            "owner": raw.get("owner", ""),
            "description": raw.get("description", ""),
            "repository_url": raw.get("repository_url", ""),
            "primary_language": raw.get("primary_language", "Unknown"),
            "languages": raw.get("languages") or [],
            "topics": raw.get("topics") or [],
            "stars": int(raw.get("stars") or 0),
            "forks": int(raw.get("forks") or 0),
            "last_updated": str(raw.get("last_updated", "")),
            "readme_summary": raw.get("readme_summary", ""),
            "contribution_guidelines_url": raw.get("contribution_guidelines_url", ""),
            "discovered_at": str(raw.get("discovered_at", "")),
            "score": raw.get("score"),
        }
    )


@router.get("", response_model=RepositoryListResponse)
async def list_repositories(
    language: Optional[str] = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> RepositoryListResponse:
    if language:
        rows = await live_search.search_repositories_live(
            language=language, limit=limit, offset=offset
        )
        items = [_to_record(r) for r in rows]
        return RepositoryListResponse(items=items, total=len(items), limit=limit, offset=offset)

    cache_key = f"repos_home:{limit}:{offset}"
    cached = _home_cache.get(cache_key)
    if cached is not None:
        return cached

    rows = weaviate_service.list_records(
        COLLECTION_REPOSITORY,
        limit=limit,
        offset=offset,
    )
    items = [_to_record(r) for r in rows]
    response = RepositoryListResponse(items=items, total=len(items), limit=limit, offset=offset)
    _home_cache.set(cache_key, response)
    return response


@router.get("/search", response_model=RepositoryListResponse)
async def search_repositories(
    q: str = Query(..., min_length=2),
    language: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> RepositoryListResponse:
    rows = await live_search.search_repositories_live(
        q=q, language=language, limit=limit, offset=offset
    )
    items = [_to_record(r) for r in rows]
    return RepositoryListResponse(items=items, total=len(items), limit=limit, offset=offset)


@router.get("/{repo_id}", response_model=RepositoryRecord)
async def get_repository(
    repo_id: str,
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> RepositoryRecord:
    if repo_id.startswith("live-gh-repo-"):
        live_row = await live_search.get_live_repository_details(repo_id)
        if live_row is not None:
            return _to_record(live_row)

    row = weaviate_service.get_by_id(COLLECTION_REPOSITORY, repo_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return _to_record(row)
