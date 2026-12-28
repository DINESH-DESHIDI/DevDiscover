"""APScheduler background worker for periodic data collection."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import Settings, get_logger, get_settings
from app.services.collection_service import get_collection_service
from app.services.weaviate_service import (
    COLLECTION_PROBLEM_CHALLENGE,
    COLLECTION_REPOSITORY,
)

logger = get_logger(__name__)


class CollectionScheduler:
    """Manages periodic background collection using APScheduler."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self._scheduler: Optional[AsyncIOScheduler] = None

    async def _job(self) -> None:
        service = get_collection_service()
        if not service.weaviate.is_configured:
            logger.warning("Skipping scheduled collection: Weaviate not configured.")
            return
        logger.info("Scheduled collection job started.")
        summary = await service.run_all()
        logger.info("Scheduled collection job finished: %s", summary)

    def start(self) -> None:
        if not self.settings.enable_scheduler:
            logger.info("Scheduler disabled via ENABLE_SCHEDULER=false.")
            return
        if self._scheduler is not None and self._scheduler.running:
            return
        self._scheduler = AsyncIOScheduler()
        interval_minutes = max(1, self.settings.collection_interval_minutes)

        # If the database has no repositories or very few problems yet, run an initial
        # collection 5 seconds after startup instead of waiting a full interval.
        first_run = None
        try:
            svc = get_collection_service()
            if svc.weaviate.is_configured:
                has_repos = len(svc.weaviate.list_records(COLLECTION_REPOSITORY, limit=1)) > 0
                has_probs = len(svc.weaviate.list_records(COLLECTION_PROBLEM_CHALLENGE, limit=3)) >= 3
                if not has_repos or not has_probs:
                    first_run = datetime.now(timezone.utc) + timedelta(seconds=5)
                    logger.info("Catalog is empty/sparse; scheduling initial collection in 5s.")
        except Exception as exc:
            logger.warning("Could not check initial catalog state: %s", exc)

        self._scheduler.add_job(
            self._job,
            trigger="interval",
            minutes=interval_minutes,
            next_run_time=first_run,
            id="discovery_collection_job",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        self._scheduler.start()
        logger.info(
            "APScheduler started (interval=%s min).",
            self.settings.collection_interval_minutes,
        )

    def stop(self) -> None:
        if self._scheduler is not None and self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            self._scheduler = None
            logger.info("APScheduler stopped.")


_scheduler: Optional[CollectionScheduler] = None


def get_scheduler() -> CollectionScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = CollectionScheduler()
    return _scheduler
