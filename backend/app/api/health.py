"""Health check endpoints for application, Weaviate Cloud, and external sources."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.services.weaviate_service import WeaviateService, get_weaviate_service

router = APIRouter(prefix="/api/health", tags=["Health"])


@router.get("")
async def health_check(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "missing_recommended_credentials": settings.missing_credentials(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/database")
async def database_health(
    weaviate_service: WeaviateService = Depends(get_weaviate_service),
) -> dict:
    if not weaviate_service.is_configured:
        return {
            "status": "not_configured",
            "provider": "weaviate_cloud",
            "configured": False,
            "message": "WEAVIATE_URL and WEAVIATE_API_KEY are not set in backend/.env.",
            "collections": {},
        }
    ok, message, collections = weaviate_service.health_check()
    return {
        "status": "connected" if ok else "error",
        "provider": "weaviate_cloud",
        "configured": True,
        "message": message,
        "collections": collections,
    }


@router.get("/sources")
async def sources_health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "sources": [
            {
                "name": "hackernews",
                "auth_mode": "public_no_key",
                "ready": True,
                "notes": "Connects automatically via official public Hacker News API.",
            },
            {
                "name": "stackexchange",
                "auth_mode": "optional_key_configured" if settings.stackexchange_key.strip() else "public_no_key",
                "ready": True,
                "notes": "Connects automatically via Stack Exchange v2.3 public API.",
            },
            {
                "name": "github",
                "auth_mode": "token_configured" if settings.github_token.strip() else "token_missing",
                "ready": bool(settings.github_token.strip()),
                "notes": (
                    "GITHUB_TOKEN configured."
                    if settings.github_token.strip()
                    else "Add GITHUB_TOKEN in backend/.env for 5,000 req/hr."
                ),
            },
            {
                "name": "gemini",
                "auth_mode": "key_configured" if settings.gemini_api_key.strip() else "key_missing",
                "ready": bool(settings.gemini_api_key.strip()),
                "model": settings.gemini_model,
            },
        ]
    }
