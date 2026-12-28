"""Live integration tests for Hacker News, Stack Exchange, GitHub, and MCP stdio tools."""

import pytest

from app.config import get_settings
from app.mcp.orchestrator import MCPOrchestrator
from app.services.github_service import GitHubService
from app.services.hackernews_service import HackerNewsService
from app.services.stackexchange_service import StackExchangeService


@pytest.mark.anyio
async def test_hackernews_public_api_live():
    hn = HackerNewsService()
    top_ids = await hn.get_top_stories(limit=5)
    assert len(top_ids) == 5

    discussions = await hn.search_relevant_discussions(
        query="Ask HN software engineering", hits_per_page=3
    )
    assert isinstance(discussions, list)


@pytest.mark.anyio
async def test_stackexchange_public_api_live():
    se = StackExchangeService()
    result = await se.search_questions(
        query="fastapi async", tagged="python;fastapi", pagesize=3
    )
    assert "items" in result
    assert len(result["items"]) >= 1
    assert result["items"][0]["url"].startswith("https://")


@pytest.mark.anyio
async def test_github_api_live():
    settings = get_settings()
    if not settings.github_token.strip():
        pytest.skip("GITHUB_TOKEN not set in backend/.env")
    gh = GitHubService(settings)
    repos = await gh.search_repositories(query="fastapi stars:>1000", per_page=2)
    assert len(repos) >= 1
    assert repos[0]["repository_url"].startswith("https://github.com/")


@pytest.mark.anyio
async def test_mcp_stdio_tools_live():
    orchestrator = MCPOrchestrator()
    hn_tools = await orchestrator.list_tools("hackernews")
    assert "search_relevant_discussions" in hn_tools

    se_tools = await orchestrator.list_tools("stackexchange")
    assert "search_questions" in se_tools

    gh_tools = await orchestrator.list_tools("github")
    assert "search_repositories" in gh_tools

    hn_data = await orchestrator.call_tool(
        "hackernews", "get_top_stories", {"limit": 3}
    )
    assert isinstance(hn_data, list)
    assert len(hn_data) == 3


@pytest.mark.anyio
async def test_live_mcp_search_service():
    from app.services.live_search_service import LiveMCPSearchService

    svc = LiveMCPSearchService()
    probs = await svc.search_problems_live(q="fastapi async", limit=3)
    assert len(probs) >= 1
    assert probs[0]["id"].startswith("live-")

    settings = get_settings()
    if settings.github_token.strip():
        repos = await svc.search_repositories_live(q="fastapi", language="Python", limit=2)
        assert len(repos) >= 1
        assert repos[0]["id"].startswith("live-gh-repo-")
