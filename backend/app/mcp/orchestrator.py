"""Central MCP orchestrator that invokes source-specific MCP servers via stdio."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.config import BASE_DIR, get_logger
from app.utils.cleaning import is_relevant_engineering_text, truncate_text
from app.utils.helpers import is_valid_http_url, utc_now_iso

logger = get_logger(__name__)


class MCPOrchestrator:
    """Coordinates tool calls across GitHub, Hacker News, and Stack Exchange MCP servers."""

    SERVER_MODULES = {
        "github": "app.mcp.github_tools",
        "hackernews": "app.mcp.hackernews_tools",
        "stackexchange": "app.mcp.stackexchange_tools",
    }

    async def call_tool(
        self, server_key: str, tool_name: str, arguments: Optional[dict[str, Any]] = None
    ) -> Any:
        """Invoke a single MCP tool on the target server via official MCP stdio transport."""
        module = self.SERVER_MODULES[server_key]
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", module],
            cwd=str(Path(BASE_DIR)),
        )
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments or {})
                if not result.content:
                    return None
                text_parts = [
                    block.text for block in result.content if hasattr(block, "text")
                ]
                raw = "\n".join(text_parts).strip()
                if not raw:
                    return None
                return json.loads(raw)

    async def list_tools(self, server_key: str) -> list[str]:
        """Discover tool names exposed by a given MCP server."""
        module = self.SERVER_MODULES[server_key]
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", module],
            cwd=str(Path(BASE_DIR)),
        )
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                response = await session.list_tools()
                return [tool.name for tool in response.tools]

    async def collect_problem_sources(
        self, hn_limit: int = 8, se_limit: int = 8
    ) -> tuple[list[dict[str, Any]], dict[str, str]]:
        """Fetch and normalize candidate engineering problems from HN and Stack Exchange."""
        collected: list[dict[str, Any]] = []
        errors: dict[str, str] = {}

        # 1. Hacker News via MCP
        try:
            hn_items = await self.call_tool(
                "hackernews",
                "search_relevant_discussions",
                {"query": "Ask HN software engineering problem", "hits_per_page": hn_limit},
            )
            for item in hn_items or []:
                title = (item.get("title") or "").strip()
                body = (item.get("text") or "").strip()
                url = item.get("url") or item.get("hn_url") or ""
                if is_relevant_engineering_text(title, body) and is_valid_http_url(url):
                    collected.append(
                        {
                            "title": title,
                            "description": truncate_text(body, 2500),
                            "source_platform": "hackernews",
                            "source_url": url,
                            "source_created_at": item.get("created_at") or utc_now_iso(),
                        }
                    )
        except Exception as exc:
            logger.warning("Hacker News MCP collection failed: %s", exc)
            errors["hackernews"] = str(exc)

        # 2. Stack Exchange via MCP
        try:
            se_resp = await self.call_tool(
                "stackexchange",
                "search_questions",
                {
                    "query": "architecture performance debugging",
                    "tagged": "python;fastapi;system-design",
                    "pagesize": se_limit,
                },
            )
            for item in (se_resp or {}).get("items", []):
                title = (item.get("title") or "").strip()
                body = (item.get("body") or "").strip()
                url = item.get("url") or ""
                if is_relevant_engineering_text(title, body) and is_valid_http_url(url):
                    collected.append(
                        {
                            "title": title,
                            "description": truncate_text(body, 2500),
                            "source_platform": "stackexchange",
                            "source_url": url,
                            "source_created_at": item.get("created_at") or utc_now_iso(),
                        }
                    )
        except Exception as exc:
            logger.warning("Stack Exchange MCP collection failed: %s", exc)
            errors["stackexchange"] = str(exc)

        return collected, errors

    async def collect_open_source_repositories(
        self, repo_limit: int = 3, issues_per_repo: int = 4
    ) -> tuple[list[dict[str, Any]], dict[str, str]]:
        """Fetch repositories, README, languages, contributing docs, and open issues via GitHub MCP."""
        repos_bundle: list[dict[str, Any]] = []
        errors: dict[str, str] = {}

        try:
            repos = await self.call_tool(
                "github",
                "search_repositories",
                {
                    "query": "stars:100..5000 good-first-issues:>1",
                    "per_page": repo_limit,
                    "page": 1,
                },
            )
            for repo in repos or []:
                owner = repo["owner"]
                name = repo["repository_name"]
                try:
                    languages = await self.call_tool(
                        "github", "get_repository_languages", {"owner": owner, "repo": name}
                    )
                    readme = await self.call_tool(
                        "github", "get_repository_readme", {"owner": owner, "repo": name}
                    )
                    contrib = await self.call_tool(
                        "github", "get_contribution_guidelines", {"owner": owner, "repo": name}
                    )
                    issues = await self.call_tool(
                        "github",
                        "search_repository_issues",
                        {"owner": owner, "repo": name, "per_page": issues_per_repo},
                    )
                    repos_bundle.append(
                        {
                            "repo": repo,
                            "languages": languages or [repo.get("primary_language", "Unknown")],
                            "readme": readme or {"found": False, "content": ""},
                            "contributing": contrib or {"found": False, "url": ""},
                            "issues": issues or [],
                        }
                    )
                except Exception as repo_exc:
                    logger.warning("Failed enriching %s/%s: %s", owner, name, repo_exc)
        except Exception as exc:
            logger.warning("GitHub MCP collection failed: %s", exc)
            errors["github"] = str(exc)

        return repos_bundle, errors
