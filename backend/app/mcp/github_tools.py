"""MCP server exposing GitHub REST API tools via the official Python MCP SDK."""

import json
from typing import Optional
from mcp.server.mcpserver import MCPServer

from app.services.github_service import GitHubService

mcp = MCPServer("github-tools")
_github = GitHubService()


@mcp.tool()
async def search_repositories(
    query: str = "stars:50..5000 good-first-issues:>1",
    language: Optional[str] = None,
    per_page: int = 10,
    page: int = 1,
) -> str:
    """Search public GitHub repositories suitable for student contributors."""
    items = await _github.search_repositories(
        query=query, language=language, per_page=per_page, page=page
    )
    return json.dumps(items)


@mcp.tool()
async def get_repository_details(owner: str, repo: str) -> str:
    """Get metadata for a GitHub repository."""
    details = await _github.get_repository_details(owner=owner, repo=repo)
    return json.dumps(details)


@mcp.tool()
async def get_repository_readme(owner: str, repo: str, max_chars: int = 4000) -> str:
    """Fetch the README content for a GitHub repository."""
    readme = await _github.get_repository_readme(owner=owner, repo=repo, max_chars=max_chars)
    return json.dumps(readme)


@mcp.tool()
async def get_repository_languages(owner: str, repo: str) -> str:
    """Get programming languages used in a GitHub repository."""
    langs = await _github.get_repository_languages(owner=owner, repo=repo)
    return json.dumps(langs)


@mcp.tool()
async def get_contribution_guidelines(owner: str, repo: str, max_chars: int = 3000) -> str:
    """Fetch CONTRIBUTING.md for a GitHub repository if available."""
    contrib = await _github.get_contribution_guidelines(
        owner=owner, repo=repo, max_chars=max_chars
    )
    return json.dumps(contrib)


@mcp.tool()
async def search_repository_issues(
    owner: str,
    repo: str,
    labels: Optional[list[str]] = None,
    per_page: int = 10,
    page: int = 1,
) -> str:
    """Fetch open non-PR issues for a GitHub repository."""
    issues = await _github.search_repository_issues(
        owner=owner, repo=repo, labels=labels, per_page=per_page, page=page
    )
    return json.dumps(issues)


@mcp.tool()
async def get_issue_details(owner: str, repo: str, issue_number: int) -> str:
    """Fetch detailed information for a specific GitHub issue."""
    issue = await _github.get_issue_details(owner=owner, repo=repo, issue_number=issue_number)
    return json.dumps(issue)


@mcp.tool()
async def search_global_issues(
    query: str = "",
    labels: Optional[list[str]] = None,
    state: str = "open",
    per_page: int = 10,
    page: int = 1,
) -> str:
    """Search open public GitHub issues across repositories by keyword and labels."""
    issues = await _github.search_global_issues(
        query=query, labels=labels, state=state, per_page=per_page, page=page
    )
    return json.dumps(issues)


if __name__ == "__main__":
    mcp.run()
