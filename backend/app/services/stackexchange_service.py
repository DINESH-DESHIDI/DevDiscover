"""Stack Exchange API v2.3 client (works automatically without an API key)."""

from __future__ import annotations

import asyncio
from typing import Any, Optional
import httpx

from app.config import Settings, get_logger, get_settings
from app.utils.cleaning import strip_html, truncate_text
from app.utils.helpers import unix_to_iso

logger = get_logger(__name__)

STACKEXCHANGE_API_BASE = "https://api.stackexchange.com/2.3"


class StackExchangeService:
    """Async client for Stack Overflow / Stack Exchange API v2.3."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def _base_params(self, site: str = "stackoverflow") -> dict[str, Any]:
        params: dict[str, Any] = {"site": site}
        if self.settings.stackexchange_key.strip():
            params["key"] = self.settings.stackexchange_key.strip()
        return params

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        url = f"{STACKEXCHANGE_API_BASE}{path}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            backoff = data.get("backoff")
            if backoff:
                logger.info("Stack Exchange requested backoff of %s seconds", backoff)
                await asyncio.sleep(min(int(backoff), 5))
            return data

    async def search_questions(
        self,
        query: str = "architecture performance debugging",
        tagged: str = "python;fastapi;system-design",
        site: str = "stackoverflow",
        pagesize: int = 10,
        page: int = 1,
    ) -> dict[str, Any]:
        params = {
            **self._base_params(site),
            "order": "desc",
            "sort": "votes",
            "q": query,
            "tagged": tagged,
            "filter": "withbody",
            "pagesize": pagesize,
            "page": page,
        }
        data = await self._get("/search/advanced", params)
        items = []
        for q in data.get("items", []):
            body = strip_html(q.get("body"))
            items.append(
                {
                    "question_id": int(q["question_id"]),
                    "title": strip_html(q.get("title")),
                    "body": truncate_text(body, 2500),
                    "tags": q.get("tags") or [],
                    "score": int(q.get("score") or 0),
                    "url": q.get("link") or "",
                    "created_at": unix_to_iso(q.get("creation_date")),
                    "is_answered": bool(q.get("is_answered")),
                }
            )
        return {
            "items": items,
            "quota_remaining": data.get("quota_remaining"),
            "has_more": bool(data.get("has_more")),
        }

    async def get_question_details(
        self, question_id: int, site: str = "stackoverflow"
    ) -> Optional[dict[str, Any]]:
        params = {**self._base_params(site), "filter": "withbody"}
        data = await self._get(f"/questions/{question_id}", params)
        items = data.get("items", [])
        if not items:
            return None
        q = items[0]
        return {
            "question_id": int(q["question_id"]),
            "title": strip_html(q.get("title")),
            "body": truncate_text(strip_html(q.get("body")), 3000),
            "tags": q.get("tags") or [],
            "score": int(q.get("score") or 0),
            "url": q.get("link") or "",
            "created_at": unix_to_iso(q.get("creation_date")),
        }

    async def get_question_answers(
        self, question_id: int, site: str = "stackoverflow", pagesize: int = 3
    ) -> list[dict[str, Any]]:
        params = {
            **self._base_params(site),
            "order": "desc",
            "sort": "votes",
            "filter": "withbody",
            "pagesize": pagesize,
        }
        data = await self._get(f"/questions/{question_id}/answers", params)
        return [
            {
                "answer_id": int(a["answer_id"]),
                "score": int(a.get("score") or 0),
                "is_accepted": bool(a.get("is_accepted")),
                "body": truncate_text(strip_html(a.get("body")), 1500),
            }
            for a in data.get("items", [])
        ]
