"""Pydantic schemas for Open Source Repositories."""

from typing import Optional
from pydantic import BaseModel, Field


class RepositoryAISummary(BaseModel):
    """Structured JSON output from Gemini summarizing a repository."""

    what_it_does: str
    student_suitability: str
    key_concepts: list[str] = Field(default_factory=list)
    estimated_difficulty: str = "Intermediate"


class RepositoryRecord(BaseModel):
    """API response schema for a stored Repository."""

    id: str
    repository_name: str
    owner: str
    description: str
    repository_url: str
    primary_language: str
    languages: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    stars: int = 0
    forks: int = 0
    last_updated: str
    readme_summary: str = ""
    contribution_guidelines_url: str = ""
    discovered_at: str
    score: Optional[float] = None


class RepositoryListResponse(BaseModel):
    items: list[RepositoryRecord]
    total: int
    limit: int
    offset: int
