"""Pydantic schemas for Open Source Contribution Issues."""

from typing import Optional
from pydantic import BaseModel, Field


class IssueAIExplanation(BaseModel):
    """Structured JSON output from Gemini explaining a GitHub issue."""

    what_repository_does: str
    what_issue_asks_for: str
    why_issue_matters: str
    required_concepts: list[str] = Field(default_factory=list)
    skills_needed: list[str] = Field(default_factory=list)
    difficulty: str = "Intermediate"
    how_to_investigate: list[str] = Field(default_factory=list)
    implementation_direction: list[str] = Field(default_factory=list)
    testing_considerations: list[str] = Field(default_factory=list)


class IssueRecord(BaseModel):
    """API response schema for a stored ContributionIssue."""

    id: str
    issue_title: str
    issue_description: str
    issue_url: str
    repository_name: str
    repository_url: str
    labels: list[str] = Field(default_factory=list)
    difficulty: str
    skills_required: list[str] = Field(default_factory=list)
    created_at: str
    updated_at: str
    status: str = "open"
    ai_explanation: Optional[str] = None
    discovered_at: str
    score: Optional[float] = None


class IssueListResponse(BaseModel):
    items: list[IssueRecord]
    total: int
    limit: int
    offset: int
