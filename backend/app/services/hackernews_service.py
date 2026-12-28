"""Hacker News public API client (no API key required)."""

from __future__ import annotations

from typing import Any, Optional
import httpx

from app.utils.cleaning import is_relevant_engineering_text, strip_html, truncate_text
from app.utils.helpers import unix_to_iso

HN_FIREBASE_BASE = "https://hacker-news.firebaseio.com/v0"
HN_ALGOLIA_BASE = "https://hn.algolia.com/api/v1"


class HackerNewsService:
    """Async client for the official Hacker News API and Algolia HN search."""

    async def _get_json(self, url: str, params: Optional[dict[str, Any]] = None) -> Any:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()

    async def get_top_stories(self, limit: int = 20) -> list[int]:
        ids = await self._get_json(f"{HN_FIREBASE_BASE}/topstories.json")
        return [int(i) for i in (ids or [])[:limit]]

    async def get_new_stories(self, limit: int = 20) -> list[int]:
        ids = await self._get_json(f"{HN_FIREBASE_BASE}/newstories.json")
        return [int(i) for i in (ids or [])[:limit]]

    async def get_story_details(self, item_id: int) -> Optional[dict[str, Any]]:
        item = await self._get_json(f"{HN_FIREBASE_BASE}/item/{item_id}.json")
        if not item or item.get("deleted") or item.get("dead"):
            return None
        title = (item.get("title") or "").strip()
        text = strip_html(item.get("text"))
        if not title:
            return None
        hn_url = f"https://news.ycombinator.com/item?id={item_id}"
        return {
            "id": int(item["id"]),
            "title": title,
            "text": truncate_text(text, 2500),
            "url": item.get("url") or hn_url,
            "hn_url": hn_url,
            "author": item.get("by") or "unknown",
            "score": int(item.get("score") or 0),
            "kids": item.get("kids") or [],
            "created_at": unix_to_iso(item.get("time")),
        }

    async def search_relevant_discussions(
        self,
        query: str = "Ask HN software engineering problem",
        hits_per_page: int = 15,
        page: int = 0,
    ) -> list[dict[str, Any]]:
        data = await self._get_json(
            f"{HN_ALGOLIA_BASE}/search",
            params={
                "query": query,
                "tags": "story",
                "hitsPerPage": hits_per_page,
                "page": page,
            },
        )
        results: list[dict[str, Any]] = []
        for hit in data.get("hits", []):
            title = (hit.get("title") or "").strip()
            text = strip_html(hit.get("story_text"))
            if not is_relevant_engineering_text(title, text):
                continue
            obj_id = hit.get("objectID")
            hn_url = f"https://news.ycombinator.com/item?id={obj_id}"
            results.append(
                {
                    "id": str(obj_id),
                    "title": title,
                    "text": truncate_text(text or title, 2500),
                    "url": hit.get("url") or hn_url,
                    "hn_url": hn_url,
                    "author": hit.get("author") or "unknown",
                    "score": int(hit.get("points") or 0),
                    "created_at": hit.get("created_at") or unix_to_iso(hit.get("created_at_i")),
                }
            )
        return results
