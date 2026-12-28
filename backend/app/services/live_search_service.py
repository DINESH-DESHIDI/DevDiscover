"""Real-time search and filtering via MCP tools with in-memory TTL caching."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Optional

from app.config import get_logger
from app.mcp.orchestrator import MCPOrchestrator
from app.services.gemini_service import GeminiService, get_gemini_service
from app.utils.cleaning import is_relevant_engineering_text, truncate_text
from app.utils.deduplication import compute_content_hash
from app.utils.helpers import TTLCache, is_valid_http_url, utc_now_iso

logger = get_logger(__name__)


class LiveMCPSearchService:
    """Executes live searches/filters through MCP servers and caches results in memory."""

    def __init__(
        self,
        orchestrator: Optional[MCPOrchestrator] = None,
        gemini_service: Optional[GeminiService] = None,
    ) -> None:
        self.orchestrator = orchestrator or MCPOrchestrator()
        self.gemini = gemini_service or get_gemini_service()
        self.search_cache = TTLCache(ttl_seconds=300, max_size=128)
        self.record_cache = TTLCache(ttl_seconds=900, max_size=512)

    def get_cached_record(self, record_id: str) -> Optional[dict[str, Any]]:
        return self.record_cache.get(record_id)

    async def search_problems_live(
        self,
        q: str = "",
        domain: Optional[str] = None,
        difficulty: Optional[str] = None,
        source_platform: Optional[str] = None,
        technology: Optional[str] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        cache_key = f"prob:{q}:{domain}:{difficulty}:{source_platform}:{technology}:{limit}:{offset}"
        cached = self.search_cache.get(cache_key)
        if cached is not None:
            return cached

        search_terms = " ".join(
            part for part in [q.strip(), technology or "", domain or ""] if part
        ).strip() or "software engineering architecture problem"

        results: list[dict[str, Any]] = []
        now = utc_now_iso()

        async def _fetch_hn() -> list[dict[str, Any]]:
            out: list[dict[str, Any]] = []
            try:
                hn_items = await self.orchestrator.call_tool(
                    "hackernews",
                    "search_relevant_discussions",
                    {
                        "query": search_terms,
                        "hits_per_page": max(limit, 12),
                        "page": offset // max(1, limit),
                    },
                )
                for item in hn_items or []:
                    title = (item.get("title") or "").strip()
                    body = (item.get("text") or "").strip()
                    url = item.get("url") or item.get("hn_url") or ""
                    if not is_relevant_engineering_text(title, body) or not is_valid_http_url(url):
                        continue
                    rec_id = f"live-hn-{item.get('id')}"
                    rec = {
                        "id": rec_id,
                        "title": title,
                        "original_problem_description": truncate_text(body, 2500),
                        "generated_problem_statement": truncate_text(body, 600),
                        "why_it_matters": "Live engineering discussion retrieved from Hacker News via MCP.",
                        "domain": domain or "Developer Tools",
                        "technologies": [technology] if technology else [],
                        "difficulty": difficulty or "Intermediate",
                        "expected_functionality": [],
                        "suggested_stack": [technology] if technology else [],
                        "required_skills": [],
                        "implementation_direction": [],
                        "possible_differentiation": "",
                        "source_platform": "hackernews",
                        "source_url": url,
                        "source_created_at": item.get("created_at") or now,
                        "discovered_at": now,
                        "generated_at": now,
                        "content_hash": compute_content_hash("hackernews", url, title),
                    }
                    self.record_cache.set(rec_id, rec)
                    out.append(rec)
            except Exception as exc:
                logger.warning("Live Hacker News MCP search failed: %s", exc)
            return out

        async def _fetch_se() -> list[dict[str, Any]]:
            out: list[dict[str, Any]] = []
            try:
                tagged = technology.lower().replace(" ", "-") if technology else "python;system-design"
                se_resp = await self.orchestrator.call_tool(
                    "stackexchange",
                    "search_questions",
                    {
                        "query": search_terms,
                        "tagged": tagged,
                        "pagesize": limit,
                        "page": (offset // max(1, limit)) + 1,
                    },
                )
                for item in (se_resp or {}).get("items", []):
                    title = (item.get("title") or "").strip()
                    body = (item.get("body") or "").strip()
                    url = item.get("url") or ""
                    if not title or not is_valid_http_url(url):
                        continue
                    rec_id = f"live-se-{item.get('question_id')}"
                    tags = item.get("tags") or []
                    rec = {
                        "id": rec_id,
                        "title": title,
                        "original_problem_description": truncate_text(body, 2500),
                        "generated_problem_statement": truncate_text(body, 600),
                        "why_it_matters": "Live engineering question retrieved from Stack Overflow via MCP.",
                        "domain": domain or "Backend Development",
                        "technologies": tags[:5],
                        "difficulty": difficulty or "Intermediate",
                        "expected_functionality": [],
                        "suggested_stack": tags[:4],
                        "required_skills": tags[:4],
                        "implementation_direction": [],
                        "possible_differentiation": "",
                        "source_platform": "stackexchange",
                        "source_url": url,
                        "source_created_at": item.get("created_at") or now,
                        "discovered_at": now,
                        "generated_at": now,
                        "content_hash": compute_content_hash("stackexchange", url, title),
                    }
                    self.record_cache.set(rec_id, rec)
                    out.append(rec)
            except Exception as exc:
                logger.warning("Live Stack Exchange MCP search failed: %s", exc)
            return out

        async def _fetch_gh() -> list[dict[str, Any]]:
            out: list[dict[str, Any]] = []
            try:
                gh_issues = await self.orchestrator.call_tool(
                    "github",
                    "search_global_issues",
                    {"query": search_terms, "per_page": limit, "page": (offset // max(1, limit)) + 1},
                )
                for item in gh_issues or []:
                    rec_id = f"live-ghprob-{item['repository_name'].replace('/', '--')}--{item['issue_number']}"
                    rec = {
                        "id": rec_id,
                        "title": item["issue_title"],
                        "original_problem_description": item["issue_description"],
                        "generated_problem_statement": truncate_text(item["issue_description"], 600),
                        "why_it_matters": f"Real open-source engineering problem in {item['repository_name']}.",
                        "domain": domain or "Developer Tools",
                        "technologies": [technology] if technology else [],
                        "difficulty": difficulty or "Intermediate",
                        "expected_functionality": [],
                        "suggested_stack": [],
                        "required_skills": [],
                        "implementation_direction": [],
                        "possible_differentiation": "",
                        "source_platform": "github",
                        "source_url": item["issue_url"],
                        "source_created_at": item["created_at"],
                        "discovered_at": now,
                        "generated_at": now,
                        "content_hash": compute_content_hash("github", item["issue_url"], item["issue_title"]),
                    }
                    self.record_cache.set(rec_id, rec)
                    out.append(rec)
            except Exception as exc:
                logger.warning("Live GitHub MCP problem search failed: %s", exc)
            return out

        tasks = []
        if source_platform in (None, "", "hackernews"):
            tasks.append(_fetch_hn())
        if source_platform in (None, "", "stackexchange"):
            tasks.append(_fetch_se())
        if source_platform == "github":
            tasks.append(_fetch_gh())

        batches = await asyncio.gather(*tasks)
        seen_urls: set[str] = set()
        seen_titles: set[str] = set()
        for batch in batches:
            for item in batch:
                norm_url = (item.get("source_url") or "").strip().lower().rstrip("/")
                norm_title = " ".join((item.get("title") or "").lower().split())
                if norm_url in seen_urls or norm_title in seen_titles:
                    continue
                seen_urls.add(norm_url)
                seen_titles.add(norm_title)
                results.append(item)

        sliced = results[:limit]
        self.search_cache.set(cache_key, sliced)
        return sliced

    async def search_repositories_live(
        self,
        q: str = "",
        language: Optional[str] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        cache_key = f"repo:{q}:{language}:{limit}:{offset}"
        cached = self.search_cache.get(cache_key)
        if cached is not None:
            return cached

        query_str = q.strip() or "stars:50..10000 good-first-issues:>1"
        page = (offset // max(1, limit)) + 1
        repos = await self.orchestrator.call_tool(
            "github",
            "search_repositories",
            {
                "query": query_str,
                "language": language,
                "per_page": limit,
                "page": page,
            },
        )
        now = utc_now_iso()
        items: list[dict[str, Any]] = []
        seen_repos: set[str] = set()
        for repo in repos or []:
            full_name = repo["full_name"]
            if full_name.lower() in seen_repos:
                continue
            seen_repos.add(full_name.lower())
            rec_id = f"live-gh-repo-{full_name.replace('/', '--')}"
            rec = {
                "id": rec_id,
                "repository_name": full_name,
                "owner": repo["owner"],
                "description": repo["description"],
                "repository_url": repo["repository_url"],
                "primary_language": repo["primary_language"],
                "languages": [repo["primary_language"]] if repo["primary_language"] != "Unknown" else [],
                "topics": repo["topics"],
                "stars": int(repo["stars"]),
                "forks": int(repo["forks"]),
                "last_updated": repo["last_updated"] or now,
                "readme_summary": repo["description"],
                "contribution_guidelines_url": "",
                "discovered_at": now,
            }
            self.record_cache.set(rec_id, rec)
            items.append(rec)

        self.search_cache.set(cache_key, items)
        return items

    async def get_live_repository_details(self, repo_id: str) -> Optional[dict[str, Any]]:
        cached = self.record_cache.get(repo_id)
        if cached is None and repo_id.startswith("live-gh-repo-"):
            slug = repo_id.removeprefix("live-gh-repo-")
            if "--" in slug:
                owner, repo = slug.split("--", 1)
                details = await self.orchestrator.call_tool(
                    "github", "get_repository_details", {"owner": owner, "repo": repo}
                )
                if details:
                    cached = {
                        "id": repo_id,
                        "repository_name": details["full_name"],
                        "owner": details["owner"],
                        "description": details["description"],
                        "repository_url": details["repository_url"],
                        "primary_language": details["primary_language"],
                        "languages": [],
                        "topics": details["topics"],
                        "stars": details["stars"],
                        "forks": details["forks"],
                        "last_updated": details["last_updated"],
                        "readme_summary": details["description"],
                        "contribution_guidelines_url": "",
                        "discovered_at": utc_now_iso(),
                    }
        if cached is None:
            return None

        # Enrich README/languages/contributing on demand if not yet fetched
        if not cached.get("contribution_guidelines_url") and "/" in cached.get("repository_name", ""):
            owner, repo = cached["repository_name"].split("/", 1)
            try:
                langs = await self.orchestrator.call_tool(
                    "github", "get_repository_languages", {"owner": owner, "repo": repo}
                )
                readme = await self.orchestrator.call_tool(
                    "github", "get_repository_readme", {"owner": owner, "repo": repo}
                )
                contrib = await self.orchestrator.call_tool(
                    "github", "get_contribution_guidelines", {"owner": owner, "repo": repo}
                )
                if langs:
                    cached["languages"] = langs
                if readme and readme.get("content"):
                    cached["readme_summary"] = truncate_text(readme["content"], 1200)
                if contrib and contrib.get("url"):
                    cached["contribution_guidelines_url"] = contrib["url"]
                self.record_cache.set(repo_id, cached)
            except Exception as exc:
                logger.warning("Failed enriching live repo %s: %s", cached["repository_name"], exc)

        return cached

    async def search_issues_live(
        self,
        q: str = "",
        difficulty: Optional[str] = None,
        label: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        cache_key = f"issue:{q}:{difficulty}:{label}:{status}:{limit}:{offset}"
        cached = self.search_cache.get(cache_key)
        if cached is not None:
            return cached

        labels = [label] if label else (["good first issue"] if difficulty == "Beginner" else None)
        page = (offset // max(1, limit)) + 1
        issues = await self.orchestrator.call_tool(
            "github",
            "search_global_issues",
            {
                "query": q.strip(),
                "labels": labels,
                "state": status or "open",
                "per_page": limit,
                "page": page,
            },
        )
        now = utc_now_iso()
        items: list[dict[str, Any]] = []
        seen_issues: set[str] = set()
        for issue in issues or []:
            issue_url = (issue.get("issue_url") or "").lower()
            if issue_url in seen_issues:
                continue
            seen_issues.add(issue_url)
            repo_slug = issue["repository_name"].replace("/", "--")
            rec_id = f"live-gh-issue-{repo_slug}--{issue['issue_number']}"
            is_beginner = any("good first issue" in lbl.lower() for lbl in issue["labels"])
            rec = {
                "id": rec_id,
                "issue_title": issue["issue_title"],
                "issue_description": issue["issue_description"],
                "issue_url": issue["issue_url"],
                "repository_name": issue["repository_name"],
                "repository_url": issue["repository_url"],
                "labels": issue["labels"],
                "difficulty": difficulty or ("Beginner" if is_beginner else "Intermediate"),
                "skills_required": [],
                "created_at": issue["created_at"],
                "updated_at": issue["updated_at"],
                "status": issue["status"],
                "ai_explanation": None,
                "discovered_at": now,
            }
            self.record_cache.set(rec_id, rec)
            items.append(rec)

        self.search_cache.set(cache_key, items)
        return items

    async def get_live_issue_details(self, issue_id: str) -> Optional[dict[str, Any]]:
        cached = self.record_cache.get(issue_id)
        if cached is None and issue_id.startswith("live-gh-issue-"):
            slug = issue_id.removeprefix("live-gh-issue-")
            parts = slug.split("--")
            if len(parts) == 3:
                owner, repo, num = parts[0], parts[1], int(parts[2])
                details = await self.orchestrator.call_tool(
                    "github",
                    "get_issue_details",
                    {"owner": owner, "repo": repo, "issue_number": num},
                )
                if details:
                    cached = {
                        "id": issue_id,
                        "issue_title": details["issue_title"],
                        "issue_description": details["issue_description"],
                        "issue_url": details["issue_url"],
                        "repository_name": details["repository_name"],
                        "repository_url": details["repository_url"],
                        "labels": details["labels"],
                        "difficulty": "Intermediate",
                        "skills_required": [],
                        "created_at": details["created_at"],
                        "updated_at": details["updated_at"],
                        "status": details["status"],
                        "ai_explanation": None,
                        "discovered_at": utc_now_iso(),
                    }
        if cached is None:
            return None

        # Generate cached Gemini explanation on-demand if not yet present
        if not cached.get("ai_explanation") and self.gemini.is_configured:
            try:
                exp = self.gemini.explain_issue(
                    repo_name=cached["repository_name"],
                    repo_description="",
                    readme_excerpt="",
                    issue_title=cached["issue_title"],
                    issue_body=cached["issue_description"],
                    labels=cached["labels"],
                )
                cached["ai_explanation"] = json.dumps(exp.model_dump())
                cached["difficulty"] = exp.difficulty
                cached["skills_required"] = exp.skills_needed
                self.record_cache.set(issue_id, cached)
            except Exception as exc:
                logger.warning("On-demand Gemini issue explanation failed: %s", exc)

        return cached


_live_search_service: Optional[LiveMCPSearchService] = None


def get_live_search_service() -> LiveMCPSearchService:
    global _live_search_service
    if _live_search_service is None:
        _live_search_service = LiveMCPSearchService()
    return _live_search_service
