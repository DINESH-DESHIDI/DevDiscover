"""Shared utility helpers for timestamps, URL validation, and TTL caching."""

from datetime import datetime, timezone
import time
from typing import Any, Optional
from urllib.parse import urlparse


class TTLCache:
    """Simple in-memory key-value cache with time-to-live expiration."""

    def __init__(self, ttl_seconds: int = 300, max_size: int = 256) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        if len(self._store) >= self.max_size:
            oldest = next(iter(self._store))
            del self._store[oldest]
        self._store[key] = (time.time() + self.ttl_seconds, value)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def unix_to_iso(ts: int | float | None) -> str:
    """Convert a Unix timestamp to ISO-8601 UTC string."""
    if not ts:
        return utc_now_iso()
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).isoformat()


def is_valid_http_url(url: str | None) -> bool:
    """Validate that a URL has an http/https scheme and a network host."""
    if not url:
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
