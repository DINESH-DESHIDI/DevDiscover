"""GitHub REST API client for discovering repositories, docs, and open issues."""

from __future__ import annotations

import base64
from typing import Any, Optional
import httpx

from app.config import Settings, get_logger, get_settings
from app.utils.cleaning import truncate_text

logger = get_logger(__name__)

GITHUB_API_BASE = "https://api.github.com"


class GitHubService:
    """Async client for the official GitHub REST API."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "StudentDeveloperDiscoveryPlatform/1.0",
        }
        if self.settings.github_token.strip():
            headers["Authorization"] = f"Bearer {self.settings.github_token.strip()}"
        return headers

    async def _get(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        url = f"{GITHUB_API_BASE}{path}"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, headers=self._headers(), params=params)
            remaining = resp.headers.get("X-RateLimit-Remaining")
            if remaining is not None and int(remaining) < 10:
                logger.warning("GitHub API rate limit low: %s remaining", remaining)
            if resp.status_code in {403, 429}:
                raise RuntimeError(
                    f"GitHub API rate limit or permission error ({resp.status_code}): {resp.text[:200]}"
                )
            resp.raise_for_status()
            return resp.json()

    async def search_repositories(
        self,
        query: str = "stars:50..5000 good-first-issues:>1",
        language: Optional[str] = None,
        per_page: int = 10,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        q = f"{query} language:{language}" if language else query
        data = await self._get(
            "/search/repositories",
            params={"q": q, "sort": "updated", "order": "desc", "per_page": per_page, "page": page},
        )
        items = []
        for repo in data.get("items", []):
            items.append(
                {
                    "repository_name": repo["name"],
                    "full_name": repo["full_name"],
                    "owner": repo["owner"]["login"],
                    "description": repo.get("description") or "",
                    "repository_url": repo["html_url"],
                    "primary_language": repo.get("language") or "Unknown",
                    "topics": repo.get("topics") or [],
                    "stars": repo.get("stargazers_count", 0),
                    "forks": repo.get("forks_count", 0),
                    "open_issues_count": repo.get("open_issues_count", 0),
                    "last_updated": repo.get("pushed_at") or repo.get("updated_at") or "",
                }
            )
        return items

    async def get_repository_details(self, owner: str, repo: str) -> dict[str, Any]:
        data = await self._get(f"/repos/{owner}/{repo}")
        return {
            "repository_name": data["name"],
            "full_name": data["full_name"],
            "owner": data["owner"]["login"],
            "description": data.get("description") or "",
            "repository_url": data["html_url"],
            "primary_language": data.get("language") or "Unknown",
            "topics": data.get("topics") or [],
            "stars": data.get("stargazers_count", 0),
            "forks": data.get("forks_count", 0),
            "open_issues_count": data.get("open_issues_count", 0),
            "last_updated": data.get("pushed_at") or data.get("updated_at") or "",
        }

    async def get_repository_languages(self, owner: str, repo: str) -> list[str]:
        data = await self._get(f"/repos/{owner}/{repo}/languages")
        return list(data.keys())

    async def get_repository_readme(self, owner: str, repo: str, max_chars: int = 4000) -> dict[str, Any]:
        try:
            data = await self._get(f"/repos/{owner}/{repo}/readme")
            encoded = data.get("content", "")
            decoded = base64.b64decode(encoded).decode("utf-8", errors="replace") if encoded else ""
            return {
                "found": True,
                "url": data.get("html_url", ""),
                "content": truncate_text(decoded, max_chars),
            }
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return {"found": False, "url": "", "content": ""}
            raise

    async def get_contribution_guidelines(self, owner: str, repo: str, max_chars: int = 3000) -> dict[str, Any]:
        for path in ("CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md"):
            try:
                data = await self._get(f"/repos/{owner}/{repo}/contents/{path}")
                encoded = data.get("content", "")
                decoded = base64.b64decode(encoded).decode("utf-8", errors="replace") if encoded else ""
                return {
                    "found": True,
                    "url": data.get("html_url", ""),
                    "content": truncate_text(decoded, max_chars),
                }
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    continue
                raise
        return {"found": False, "url": "", "content": ""}

    async def search_repository_issues(
        self,
        owner: str,
        repo: str,
        labels: Optional[list[str]] = None,
        per_page: int = 10,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "state": "open",
            "sort": "updated",
            "direction": "desc",
            "per_page": per_page,
            "page": page,
        }
        if labels:
            params["labels"] = ",".join(labels)
        data = await self._get(f"/repos/{owner}/{repo}/issues", params=params)
        issues = []
        for item in data:
            if "pull_request" in item:
                continue
            issues.append(
                {
                    "issue_number": item["number"],
                    "issue_title": item["title"],
                    "issue_description": truncate_text(item.get("body") or "", 3000),
                    "issue_url": item["html_url"],
                    "repository_name": f"{owner}/{repo}",
                    "repository_url": f"https://github.com/{owner}/{repo}",
                    "labels": [lbl["name"] for lbl in item.get("labels", [])],
                    "created_at": item["created_at"],
                    "updated_at": item["updated_at"],
                    "status": item["state"],
                }
            )
        return issues

    async def get_issue_details(self, owner: str, repo: str, issue_number: int) -> dict[str, Any]:
        item = await self._get(f"/repos/{owner}/{repo}/issues/{issue_number}")
        return {
            "issue_number": item["number"],
            "issue_title": item["title"],
            "issue_description": truncate_text(item.get("body") or "", 4000),
            "issue_url": item["html_url"],
            "repository_name": f"{owner}/{repo}",
            "repository_url": f"https://github.com/{owner}/{repo}",
            "labels": [lbl["name"] for lbl in item.get("labels", [])],
            "created_at": item["created_at"],
            "updated_at": item["updated_at"],
            "status": item["state"],
        }

    async def search_global_issues(
        self,
        query: str = "",
        labels: Optional[list[str]] = None,
        state: str = "open",
        per_page: int = 10,
        page: int = 1,
    ) -> list[dict[str, Any]]:
        """Search public GitHub issues across repositories via /search/issues."""
        parts = ["is:issue", f"is:{state}"]
        if query.strip():
            parts.append(query.strip())
        if labels:
            for lbl in labels:
                if lbl.strip():
                    parts.append(f'label:"{lbl.strip()}"')
        data = await self._get(
            "/search/issues",
            params={
                "q": " ".join(parts),
                "sort": "updated",
                "order": "desc",
                "per_page": per_page,
                "page": page,
            },
        )
        issues: list[dict[str, Any]] = []
        for item in data.get("items", []):
            repo_api_url = item.get("repository_url", "")
            repo_name = "/".join(repo_api_url.rstrip("/").split("/")[-2:]) if repo_api_url else "unknown/repo"
            issues.append(
                {
                    "issue_number": item["number"],
                    "issue_title": item["title"],
                    "issue_description": truncate_text(item.get("body") or "", 3000),
                    "issue_url": item["html_url"],
                    "repository_name": repo_name,
                    "repository_url": f"https://github.com/{repo_name}",
                    "labels": [lbl["name"] for lbl in item.get("labels", [])],
                    "created_at": item["created_at"],
                    "updated_at": item["updated_at"],
                    "status": item["state"],
                }
            )
        return issues
