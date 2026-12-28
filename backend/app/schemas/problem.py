"""Pydantic schemas for Problem Discovery."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

DifficultyLevel = Literal["Beginner", "Intermediate", "Advanced"]

ALLOWED_DOMAINS = [
    "Artificial Intelligence",
    "Agentic AI",
    "Machine Learning",
    "Backend Development",
    "Frontend Development",
    "Full-Stack Development",
    "Database Engineering",
    "DevOps and Cloud",
    "System Design",
    "Developer Tools",
]


class ProblemChallengeAIOutput(BaseModel):
    """Structured JSON output expected from Gemini for a problem record."""

    is_valid_engineering_problem: bool
    rejection_reason: Optional[str] = None
    title: str = ""
    generated_problem_statement: str = ""
    why_it_matters: str = ""
    domain: str = "Developer Tools"
    technologies: list[str] = Field(default_factory=list)
    difficulty: DifficultyLevel = "Intermediate"
    expected_functionality: list[str] = Field(default_factory=list)
    suggested_stack: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    implementation_direction: list[str] = Field(default_factory=list)
    possible_differentiation: str = ""


class ProblemChallengeRecord(BaseModel):
    """API response schema for a stored ProblemChallenge."""

    id: str
    title: str
    original_problem_description: str
    generated_problem_statement: str
    why_it_matters: str = ""
    domain: str
    technologies: list[str] = Field(default_factory=list)
    difficulty: str
    expected_functionality: list[str] = Field(default_factory=list)
    suggested_stack: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    implementation_direction: list[str] = Field(default_factory=list)
    possible_differentiation: str = ""
    source_platform: str
    source_url: str
    source_created_at: str
    discovered_at: str
    generated_at: str
    content_hash: str
    score: Optional[float] = None


class ProblemListResponse(BaseModel):
    items: list[ProblemChallengeRecord]
    total: int
    limit: int
    offset: int


class SimilarProblemsResponse(BaseModel):
    source_problem_id: str
    similar_problems: list[ProblemChallengeRecord]
    grounded_comparison: Optional[str] = None
