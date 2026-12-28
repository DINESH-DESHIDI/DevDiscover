"""Stable content hashing and deduplication helpers."""

import hashlib
from typing import Iterable, TypeVar

T = TypeVar("T")


def compute_content_hash(*parts: str) -> str:
    """Compute a deterministic SHA-256 hex digest from normalized text parts."""
    normalized = "|".join(" ".join(p.lower().split()) for p in parts if p)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def deduplicate_by_key(items: Iterable[T], key_fn) -> list[T]:
    """Preserve order while removing duplicate items by a key function."""
    seen: set[str] = set()
    unique: list[T] = []
    for item in items:
        key = key_fn(item)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique
