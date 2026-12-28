"""MCP server exposing Hacker News public API tools via the official Python MCP SDK."""

import json
from mcp.server.mcpserver import MCPServer

from app.services.hackernews_service import HackerNewsService

mcp = MCPServer("hackernews-tools")
_hn = HackerNewsService()


@mcp.tool()
async def get_top_stories(limit: int = 15) -> str:
    """Fetch IDs of current top stories from Hacker News."""
    ids = await _hn.get_top_stories(limit=limit)
    return json.dumps(ids)


@mcp.tool()
async def get_new_stories(limit: int = 15) -> str:
    """Fetch IDs of newest stories from Hacker News."""
    ids = await _hn.get_new_stories(limit=limit)
    return json.dumps(ids)


@mcp.tool()
async def get_story_details(item_id: int) -> str:
    """Fetch cleaned story details for a Hacker News item ID."""
    story = await _hn.get_story_details(item_id=item_id)
    return json.dumps(story)


@mcp.tool()
async def search_relevant_discussions(
    query: str = "Ask HN software engineering problem",
    hits_per_page: int = 10,
    page: int = 0,
) -> str:
    """Search Hacker News discussions for software engineering topics."""
    items = await _hn.search_relevant_discussions(
        query=query, hits_per_page=hits_per_page, page=page
    )
    return json.dumps(items)


if __name__ == "__main__":
    mcp.run()
