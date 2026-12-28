"""Text cleaning and noise-filtering utilities for external developer sources."""

import html
import re
from typing import Optional

HTML_TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")

SPAM_OR_OFFTOPIC_KEYWORDS = (
    "who is hiring",
    "hiring?",
    "looking for work",
    "salary",
    "stock market",
    "crypto price",
    "politics",
    "obituary",
)


def strip_html(text: Optional[str]) -> str:
    """Remove HTML tags and unescape entities cleanly."""
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = HTML_TAG_RE.sub(" ", unescaped)
    return WHITESPACE_RE.sub(" ", cleaned).strip()


def truncate_text(text: str, max_chars: int = 3000) -> str:
    """Truncate long text safely without breaking cleanly at the boundary."""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def is_relevant_engineering_text(title: str, body: str = "") -> bool:
    """Quick deterministic filter to drop empty, spam, or non-engineering posts."""
    combined = f"{title} {body}".strip()
    if len(title.strip()) < 10 or len(combined) < 40:
        return False
    lowered = combined.lower()
    return not any(keyword in lowered for keyword in SPAM_OR_OFFTOPIC_KEYWORDS)
