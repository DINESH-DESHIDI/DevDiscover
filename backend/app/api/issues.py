"""Open Source Contribution Issues REST endpoints.

- Default browsing (no search/filters): serves stored records from Weaviate DB + TTL cache.
- Active search or filters: queries GitHub issues live via MCP tools + TTL cache.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.issue import IssueListResponse, IssueRecord
from app.services.live_search_service import LiveMCPSearchService, get_live_search_service
from app.services.weaviate_service import (
    COLLECTION_CONTRIBUTION_ISSUE,
    WeaviateService,
    get_weaviate_service,
)
from app.utils.helpers import TTLCache

router = APIRouter(prefix="/api/issues", tags=["Open Source Issues"])
_home_cache = TTLCache(ttl_seconds=120, max_size=32)


def _to_record(raw: dict) -> IssueRecord:
    return IssueRecord.model_validate(
        {
            "id": raw["id"],
            "issue_title": raw.get("issue_title", ""),
            "issue_description": raw.get("issue_description", ""),
            "issue_url": raw.get("issue_url", ""),
            "repository_name": raw.get("repository_name", ""),
            "repository_url": raw.get("repository_url", ""),
            "labels": raw.get("labels") or [],
            "difficulty": raw.get("difficulty", "Intermediate"),
            "skills_required": raw.get("skills_required") or [],
            "created_at": str(raw.get("created_at", "")),
            "updated_at": str(raw.get("updated_at", "")),
            "status": raw.get("status", "open"),
            "ai_explanation": raw.get("ai_explanation") or None,
            "discovered_at": str(raw.get("discovered_at", "")),
            "score": raw.get("score"),
        }
    )


@router.get("", response_model=IssueListResponse)
async def list_issues(
    difficulty: Optional[str] = None,
    status: Optional[str] = None,
    label: Optional[str] = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> IssueListResponse:
    has_filters = any([difficulty, status, label])
    if has_filters:
        rows = await live_search.search_issues_live(
            difficulty=difficulty,
            label=label,
            status=status,
            limit=limit,
            offset=offset,
        )
        items = [_to_record(r) for r in rows]
        return IssueListResponse(items=items, total=len(items), limit=limit, offset=offset)

    cache_key = f"issues_home:{limit}:{offset}"
    cached = _home_cache.get(cache_key)
    if cached is not None:
        return cached

    rows = weaviate_service.list_records(
        COLLECTION_CONTRIBUTION_ISSUE,
        limit=limit,
        offset=offset,
    )
    items = [_to_record(r) for r in rows]
    response = IssueListResponse(items=items, total=len(items), limit=limit, offset=offset)
    _home_cache.set(cache_key, response)
    return response


@router.get("/search", response_model=IssueListResponse)
async def search_issues(
    q: str = Query(..., min_length=2),
    difficulty: Optional[str] = None,
    status: Optional[str] = None,
    label: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> IssueListResponse:
    rows = await live_search.search_issues_live(
        q=q,
        difficulty=difficulty,
        label=label,
        status=status,
        limit=limit,
        offset=offset,
    )
    items = [_to_record(r) for r in rows]
    return IssueListResponse(items=items, total=len(items), limit=limit, offset=offset)


@router.get("/{issue_id}", response_model=IssueRecord)
async def get_issue(
    issue_id: str,
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> IssueRecord:
    if issue_id.startswith("live-gh-issue-"):
        live_row = await live_search.get_live_issue_details(issue_id)
        if live_row is not None:
            return _to_record(live_row)

    row = weaviate_service.get_by_id(COLLECTION_CONTRIBUTION_ISSUE, issue_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Contribution issue not found.")
    return _to_record(row)
