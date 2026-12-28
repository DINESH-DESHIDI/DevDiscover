"""Collection service coordinating Problem Discovery and Open Source Discovery pipelines."""

from __future__ import annotations

import json
from typing import Any, Optional

from app.config import get_logger
from app.mcp.orchestrator import MCPOrchestrator
from app.services.embedding_service import EmbeddingService, get_embedding_service
from app.services.gemini_service import GeminiService, get_gemini_service
from app.services.weaviate_service import (
    COLLECTION_CONTRIBUTION_ISSUE,
    COLLECTION_PROBLEM_CHALLENGE,
    COLLECTION_REPOSITORY,
    WeaviateService,
    get_weaviate_service,
)
from app.utils.cleaning import truncate_text
from app.utils.deduplication import compute_content_hash
from app.utils.helpers import utc_now_iso

logger = get_logger(__name__)


class CollectionService:
    """Runs Problem Discovery and Open Source Discovery end-to-end and tracks status."""

    def __init__(
        self,
        orchestrator: Optional[MCPOrchestrator] = None,
        weaviate_service: Optional[WeaviateService] = None,
        embedding_service: Optional[EmbeddingService] = None,
        gemini_service: Optional[GeminiService] = None,
    ) -> None:
        self.orchestrator = orchestrator or MCPOrchestrator()
        self.weaviate = weaviate_service or get_weaviate_service()
        self.embeddings = embedding_service or get_embedding_service()
        self.gemini = gemini_service or get_gemini_service()

        self.is_running: bool = False
        self.last_run_at: Optional[str] = None
        self.last_summary: dict[str, Any] = {}

    async def run_problem_discovery(self, hn_limit: int = 8, se_limit: int = 8) -> dict[str, Any]:
        """Collect engineering problems from HN & Stack Exchange, enrich with Gemini, and store."""
        raw_items, errors = await self.orchestrator.collect_problem_sources(
            hn_limit=hn_limit, se_limit=se_limit
        )
        inserted = 0
        skipped_duplicates = 0
        filtered_out = 0

        for item in raw_items:
            content_hash = compute_content_hash(item["source_platform"], item["source_url"], item["title"])
            if self.weaviate.exists_by_content_hash(COLLECTION_PROBLEM_CHALLENGE, content_hash):
                skipped_duplicates += 1
                continue

            now = utc_now_iso()
            if self.gemini.is_configured:
                try:
                    ai_out = self.gemini.analyze_problem(
                        title=item["title"],
                        description=item["description"],
                        source_platform=item["source_platform"],
                    )
                    if not ai_out.is_valid_engineering_problem:
                        filtered_out += 1
                        continue
                    props = {
                        "title": ai_out.title or item["title"],
                        "original_problem_description": item["description"],
                        "generated_problem_statement": ai_out.generated_problem_statement,
                        "why_it_matters": ai_out.why_it_matters,
                        "domain": ai_out.domain,
                        "technologies": ai_out.technologies,
                        "difficulty": ai_out.difficulty,
                        "expected_functionality": ai_out.expected_functionality,
                        "suggested_stack": ai_out.suggested_stack,
                        "required_skills": ai_out.required_skills,
                        "implementation_direction": ai_out.implementation_direction,
                        "possible_differentiation": ai_out.possible_differentiation,
                        "source_platform": item["source_platform"],
                        "source_url": item["source_url"],
                        "source_created_at": item["source_created_at"],
                        "discovered_at": now,
                        "generated_at": now,
                        "content_hash": content_hash,
                    }
                except Exception as exc:
                    logger.warning("Gemini problem analysis failed, storing raw fallback: %s", exc)
                    props = self._raw_problem_fallback(item, content_hash, now)
            else:
                props = self._raw_problem_fallback(item, content_hash, now)

            vector = self.embeddings.embed_passage(
                f"{props['title']}. {props['generated_problem_statement']}"
            )
            _, created = self.weaviate.insert_record(
                COLLECTION_PROBLEM_CHALLENGE,
                properties=props,
                vector=vector,
                unique_key=content_hash,
            )
            if created:
                inserted += 1
            else:
                skipped_duplicates += 1

        return {
            "fetched": len(raw_items),
            "inserted": inserted,
            "skipped_duplicates": skipped_duplicates,
            "filtered_out": filtered_out,
            "errors": errors,
        }

    @staticmethod
    def _raw_problem_fallback(item: dict[str, Any], content_hash: str, now: str) -> dict[str, Any]:
        return {
            "title": item["title"],
            "original_problem_description": item["description"],
            "generated_problem_statement": item["description"],
            "why_it_matters": "",
            "domain": "Developer Tools",
            "technologies": [],
            "difficulty": "Intermediate",
            "expected_functionality": [],
            "suggested_stack": [],
            "required_skills": [],
            "implementation_direction": [],
            "possible_differentiation": "",
            "source_platform": item["source_platform"],
            "source_url": item["source_url"],
            "source_created_at": item["source_created_at"],
            "discovered_at": now,
            "generated_at": now,
            "content_hash": content_hash,
        }

    async def run_open_source_discovery(
        self, repo_limit: int = 5, issues_per_repo: int = 3
    ) -> dict[str, Any]:
        """Collect GitHub repos & open issues, explain with Gemini, embed, and store."""
        bundles, errors = await self.orchestrator.collect_open_source_repositories(
            repo_limit=repo_limit, issues_per_repo=issues_per_repo
        )
        repos_inserted = 0
        issues_inserted = 0

        for bundle in bundles:
            repo = bundle["repo"]
            languages = bundle["languages"]
            readme_text = bundle["readme"].get("content", "")
            contrib_url = bundle["contributing"].get("url", "")
            now = utc_now_iso()

            repo_hash = compute_content_hash("github_repo", repo["repository_url"])
            readme_summary = truncate_text(readme_text, 600)
            if self.gemini.is_configured and not self.weaviate.exists_by_content_hash(
                COLLECTION_REPOSITORY, repo_hash
            ):
                try:
                    summary_obj = self.gemini.summarize_repository(
                        full_name=repo["full_name"],
                        description=repo["description"],
                        languages=languages,
                        readme_excerpt=readme_text,
                    )
                    readme_summary = summary_obj.what_it_does
                except Exception as exc:
                    logger.warning("Gemini repo summary failed for %s: %s", repo["full_name"], exc)

            repo_props = {
                "repository_name": repo["full_name"],
                "owner": repo["owner"],
                "description": repo["description"],
                "repository_url": repo["repository_url"],
                "primary_language": repo["primary_language"],
                "languages": languages,
                "topics": repo["topics"],
                "stars": int(repo["stars"]),
                "forks": int(repo["forks"]),
                "last_updated": repo["last_updated"] or now,
                "readme_summary": readme_summary,
                "contribution_guidelines_url": contrib_url,
                "discovered_at": now,
                "content_hash": repo_hash,
            }
            repo_vec = self.embeddings.embed_passage(
                f"{repo['full_name']}. {repo['description']}. {' '.join(languages)}"
            )
            _, repo_created = self.weaviate.insert_record(
                COLLECTION_REPOSITORY,
                properties=repo_props,
                vector=repo_vec,
                unique_key=repo_hash,
            )
            if repo_created:
                repos_inserted += 1

            for issue in bundle["issues"]:
                issue_hash = compute_content_hash("github_issue", issue["issue_url"])
                if self.weaviate.exists_by_content_hash(COLLECTION_CONTRIBUTION_ISSUE, issue_hash):
                    continue

                difficulty = "Beginner" if "good first issue" in [l.lower() for l in issue["labels"]] else "Intermediate"
                skills_required: list[str] = [repo["primary_language"]] if repo["primary_language"] != "Unknown" else []
                ai_explanation: Optional[str] = None

                if self.gemini.is_configured:
                    try:
                        exp = self.gemini.explain_issue(
                            repo_name=repo["full_name"],
                            repo_description=repo["description"],
                            readme_excerpt=readme_text,
                            issue_title=issue["issue_title"],
                            issue_body=issue["issue_description"],
                            labels=issue["labels"],
                        )
                        difficulty = exp.difficulty
                        skills_required = exp.skills_needed or skills_required
                        ai_explanation = json.dumps(exp.model_dump())
                    except Exception as exc:
                        logger.warning("Gemini issue explanation failed: %s", exc)

                issue_props = {
                    "issue_title": issue["issue_title"],
                    "issue_description": issue["issue_description"],
                    "issue_url": issue["issue_url"],
                    "repository_name": issue["repository_name"],
                    "repository_url": issue["repository_url"],
                    "labels": issue["labels"],
                    "difficulty": difficulty,
                    "skills_required": skills_required,
                    "created_at": issue["created_at"],
                    "updated_at": issue["updated_at"],
                    "status": issue["status"],
                    "ai_explanation": ai_explanation or "",
                    "discovered_at": now,
                    "content_hash": issue_hash,
                }
                issue_vec = self.embeddings.embed_passage(
                    f"{issue['repository_name']} {issue['issue_title']} {issue['issue_description']}"
                )
                _, issue_created = self.weaviate.insert_record(
                    COLLECTION_CONTRIBUTION_ISSUE,
                    properties=issue_props,
                    vector=issue_vec,
                    unique_key=issue_hash,
                )
                if issue_created:
                    issues_inserted += 1

        return {
            "repositories_fetched": len(bundles),
            "repositories_inserted": repos_inserted,
            "issues_inserted": issues_inserted,
            "errors": errors,
        }

    async def run_all(self) -> dict[str, Any]:
        """Run both pipelines sequentially while preventing overlapping runs."""
        if self.is_running:
            return {"status": "already_running"}
        self.is_running = True
        try:
            self.weaviate.ensure_collections()
            problems_summary = await self.run_problem_discovery()
            oss_summary = await self.run_open_source_discovery()
            self.last_run_at = utc_now_iso()
            self.last_summary = {
                "status": "completed",
                "last_run_at": self.last_run_at,
                "problems": problems_summary,
                "open_source": oss_summary,
            }
            return self.last_summary
        finally:
            self.is_running = False


_collection_service: Optional[CollectionService] = None


def get_collection_service() -> CollectionService:
    global _collection_service
    if _collection_service is None:
        _collection_service = CollectionService()
    return _collection_service
