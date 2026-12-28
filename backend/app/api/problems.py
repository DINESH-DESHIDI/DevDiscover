"""Problem Discovery REST endpoints.

- Default browsing (no search/filters): serves stored records from Weaviate DB + TTL cache.
- Active search or filtering: queries live developer sources via MCP tools + TTL cache.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.problem import (
    ProblemChallengeRecord,
    ProblemListResponse,
    SimilarProblemsResponse,
)
from app.services.live_search_service import LiveMCPSearchService, get_live_search_service
from app.services.rag_service import RAGService, get_rag_service
from app.services.weaviate_service import (
    COLLECTION_PROBLEM_CHALLENGE,
    WeaviateService,
    get_weaviate_service,
)
from app.utils.helpers import TTLCache

router = APIRouter(prefix="/api/problems", tags=["Problem Discovery"])
_home_cache = TTLCache(ttl_seconds=120, max_size=32)


def _to_record(raw: dict) -> ProblemChallengeRecord:
    return ProblemChallengeRecord.model_validate(
        {
            "id": raw["id"],
            "title": raw.get("title", ""),
            "original_problem_description": raw.get("original_problem_description", ""),
            "generated_problem_statement": raw.get("generated_problem_statement", ""),
            "why_it_matters": raw.get("why_it_matters", ""),
            "domain": raw.get("domain", "Developer Tools"),
            "technologies": raw.get("technologies") or [],
            "difficulty": raw.get("difficulty", "Intermediate"),
            "expected_functionality": raw.get("expected_functionality") or [],
            "suggested_stack": raw.get("suggested_stack") or [],
            "required_skills": raw.get("required_skills") or [],
            "implementation_direction": raw.get("implementation_direction") or [],
            "possible_differentiation": raw.get("possible_differentiation", ""),
            "source_platform": raw.get("source_platform", ""),
            "source_url": raw.get("source_url", ""),
            "source_created_at": str(raw.get("source_created_at", "")),
            "discovered_at": str(raw.get("discovered_at", "")),
            "generated_at": str(raw.get("generated_at", "")),
            "content_hash": raw.get("content_hash", ""),
            "score": raw.get("score"),
        }
    )


@router.get("", response_model=ProblemListResponse)
async def list_problems(
    domain: Optional[str] = None,
    difficulty: Optional[str] = None,
    source_platform: Optional[str] = None,
    technology: Optional[str] = None,
    date_from: Optional[str] = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> ProblemListResponse:
    has_filters = any([domain, difficulty, source_platform, technology, date_from])
    if has_filters:
        rows = await live_search.search_problems_live(
            domain=domain,
            difficulty=difficulty,
            source_platform=source_platform,
            technology=technology,
            limit=limit,
            offset=offset,
        )
        items = [_to_record(r) for r in rows]
        if date_from:
            items = [i for i in items if i.source_created_at >= date_from]
        return ProblemListResponse(items=items, total=len(items), limit=limit, offset=offset)

    cache_key = f"problems_home:{limit}:{offset}"
    cached = _home_cache.get(cache_key)
    if cached is not None:
        return cached

    rows = weaviate_service.list_records(
        COLLECTION_PROBLEM_CHALLENGE,
        limit=limit,
        offset=offset,
    )
    items = [_to_record(r) for r in rows]
    response = ProblemListResponse(items=items, total=len(items), limit=limit, offset=offset)
    _home_cache.set(cache_key, response)
    return response


@router.get("/search", response_model=ProblemListResponse)
async def search_problems(
    q: str = Query(..., min_length=2),
    domain: Optional[str] = None,
    difficulty: Optional[str] = None,
    source_platform: Optional[str] = None,
    technology: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> ProblemListResponse:
    rows = await live_search.search_problems_live(
        q=q,
        domain=domain,
        difficulty=difficulty,
        source_platform=source_platform,
        technology=technology,
        limit=limit,
        offset=offset,
    )
    items = [_to_record(r) for r in rows]
    return ProblemListResponse(items=items, total=len(items), limit=limit, offset=offset)


@router.get("/{problem_id}", response_model=ProblemChallengeRecord)
async def get_problem(
    problem_id: str,
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> ProblemChallengeRecord:
    live_row = live_search.get_cached_record(problem_id)
    if live_row is not None:
        return _to_record(live_row)

    row = weaviate_service.get_by_id(COLLECTION_PROBLEM_CHALLENGE, problem_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Problem challenge not found.")
    return _to_record(row)


@router.get("/{problem_id}/similar", response_model=SimilarProblemsResponse)
async def get_similar_problems(
    problem_id: str,
    limit: int = Query(default=4, ge=1, le=10),
    rag_service: RAGService = Depends(get_rag_service),
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
    live_search: LiveMCPSearchService = Depends(get_live_search_service),
) -> SimilarProblemsResponse:
    live_row = live_search.get_cached_record(problem_id)
    if live_row is not None:
        query_text = f"{live_row.get('title', '')}. {live_row.get('generated_problem_statement', '')}"
        similar_rows = rag_service.retrieve_similar(
            COLLECTION_PROBLEM_CHALLENGE, query_text=query_text, limit=limit
        )
        return SimilarProblemsResponse(
            source_problem_id=problem_id,
            similar_problems=[_to_record(r) for r in similar_rows],
            grounded_comparison=None,
        )

    if weaviate_service.get_by_id(COLLECTION_PROBLEM_CHALLENGE, problem_id) is None:
        raise HTTPException(status_code=404, detail="Problem challenge not found.")
    similar_rows, comparison = rag_service.find_similar_problems_with_explanation(
        problem_id=problem_id, limit=limit
    )
    return SimilarProblemsResponse(
        source_problem_id=problem_id,
        similar_problems=[_to_record(r) for r in similar_rows],
        grounded_comparison=comparison,
    )
