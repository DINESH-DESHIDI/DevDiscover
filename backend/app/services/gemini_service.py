"""Gemini Developer API service for structured extraction, classification, and explanations."""

from __future__ import annotations

import json
import time
from typing import Any, Optional, Type, TypeVar
from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import Settings, get_logger, get_settings
from app.schemas.issue import IssueAIExplanation
from app.schemas.problem import ALLOWED_DOMAINS, ProblemChallengeAIOutput
from app.schemas.repository import RepositoryAISummary

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


class GeminiService:
    """Wrapper around the official google-genai SDK with Pydantic JSON validation."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self._client: Optional[genai.Client] = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.gemini_api_key.strip())

    def _get_client(self) -> genai.Client:
        if not self.is_configured:
            raise RuntimeError("GEMINI_API_KEY is not configured in backend/.env.")
        if self._client is None:
            self._client = genai.Client(api_key=self.settings.gemini_api_key.strip())
        return self._client

    def _generate_structured(self, prompt: str, schema: Type[T]) -> T:
        client = self._get_client()
        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=0.2,
                    ),
                )
                raw_text = (response.text or "").strip()
                if not raw_text:
                    raise ValueError("Gemini returned an empty response.")
                data = json.loads(raw_text)
                return schema.model_validate(data)
            except Exception as exc:
                last_exc = exc
                msg = str(exc)
                if attempt < 2 and ("503" in msg or "429" in msg or "UNAVAILABLE" in msg):
                    time.sleep(2 * (attempt + 1))
                    continue
                raise
        raise last_exc or RuntimeError("Gemini generation failed.")

    def analyze_problem(
        self, title: str, description: str, source_platform: str
    ) -> ProblemChallengeAIOutput:
        """Classify an engineering discussion and turn it into a structured project challenge."""
        prompt = f"""
You are mentoring a college software engineering student.
Analyze the following real-world developer discussion from {source_platform}:

Title: {title}
Description: {description}

Instructions:
1. Determine if this is a genuine software engineering problem that can inspire a student project.
   Set is_valid_engineering_problem=false if it is spam, career advice, politics, or non-technical.
2. Classify domain into one of: {", ".join(ALLOWED_DOMAINS)}.
3. Estimate difficulty as Beginner, Intermediate, or Advanced.
4. Generate a clear, practical project challenge statement, why it matters, expected functionality,
   suggested technologies/stack, required skills, implementation direction, and possible differentiation.
5. Do NOT falsely claim the idea is completely new.
"""
        return self._generate_structured(prompt, ProblemChallengeAIOutput)

    def summarize_repository(
        self, full_name: str, description: str, languages: list[str], readme_excerpt: str
    ) -> RepositoryAISummary:
        """Explain what an open-source repository does and how suitable it is for students."""
        prompt = f"""
Summarize this GitHub repository for a college student developer based ONLY on the provided evidence.
Do NOT invent file paths or features not mentioned below.

Repository: {full_name}
Description: {description}
Languages: {", ".join(languages)}
README Excerpt:
{readme_excerpt}
"""
        return self._generate_structured(prompt, RepositoryAISummary)

    def explain_issue(
        self,
        repo_name: str,
        repo_description: str,
        readme_excerpt: str,
        issue_title: str,
        issue_body: str,
        labels: list[str],
    ) -> IssueAIExplanation:
        """Generate a student-friendly contribution guide grounded in retrieved repo/issue data."""
        prompt = f"""
Explain this GitHub issue to a student contributor based ONLY on the provided repository and issue text.
Do NOT invent file paths, function names, or code details that are not present below.

Repository: {repo_name}
Repository Description: {repo_description}
README Excerpt: {readme_excerpt}
Issue Title: {issue_title}
Issue Labels: {", ".join(labels)}
Issue Description:
{issue_body}
"""
        return self._generate_structured(prompt, IssueAIExplanation)

    def generate_grounded_rag_answer(self, query: str, evidence_items: list[dict[str, Any]]) -> str:
        """Generate a grounded comparison/explanation strictly from retrieved Weaviate evidence."""
        client = self._get_client()
        evidence_text = "\n\n".join(
            f"- Title: {item.get('title') or item.get('repository_name') or item.get('issue_title')}\n"
            f"  URL: {item.get('source_url') or item.get('repository_url') or item.get('issue_url')}\n"
            f"  Summary: {item.get('generated_problem_statement') or item.get('description') or item.get('issue_description', '')[:400]}"
            for item in evidence_items
        )
        prompt = f"""
Answer the student's query using ONLY the retrieved evidence below.
Cite the relevant titles and URLs. Do not claim any idea is completely novel.

Query: {query}

Retrieved Evidence:
{evidence_text}
"""
        response = client.models.generate_content(
            model=self.settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.2),
        )
        return (response.text or "").strip()


_gemini_service: Optional[GeminiService] = None


def get_gemini_service() -> GeminiService:
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
