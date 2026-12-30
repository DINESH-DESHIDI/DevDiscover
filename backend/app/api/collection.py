"""Protected collection management endpoints."""

import secrets
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, status

from app.config import Settings, get_settings
from app.services.collection_service import CollectionService, get_collection_service

router = APIRouter(prefix="/api/collection", tags=["Collection"])


def _verify_admin_key(
    x_admin_key: Optional[str] = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    expected = settings.admin_api_key.strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Manual collection trigger is disabled until ADMIN_API_KEY is configured in backend/.env.",
        )
    if not x_admin_key or not secrets.compare_digest(x_admin_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Admin-Key header.",
        )


@router.post("/run", dependencies=[Depends(_verify_admin_key)])
async def trigger_collection(
    background_tasks: BackgroundTasks,
    service: CollectionService = Depends(get_collection_service),
) -> dict:
    if service.is_running:
        return {"status": "already_running", "message": "A collection run is already in progress."}
    background_tasks.add_task(service.run_all)
    return {"status": "started", "message": "Background collection run started."}


@router.get("/status")
async def collection_status(
    service: CollectionService = Depends(get_collection_service),
) -> dict:
    return {
        "is_running": service.is_running,
        "last_run_at": service.last_run_at,
        "last_summary": service.last_summary,
    }
