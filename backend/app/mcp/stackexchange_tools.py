"""MCP server exposing Stack Exchange API v2.3 tools via the official Python MCP SDK."""

import json
from mcp.server.mcpserver import MCPServer

from app.services.stackexchange_service import StackExchangeService

mcp = MCPServer("stackexchange-tools")
_se = StackExchangeService()


@mcp.tool()
async def search_questions(
    query: str = "architecture performance debugging",
    tagged: str = "python;fastapi;system-design",
    site: str = "stackoverflow",
    pagesize: int = 10,
    page: int = 1,
) -> str:
    """Search Stack Exchange / Stack Overflow questions."""
    result = await _se.search_questions(
        query=query, tagged=tagged, site=site, pagesize=pagesize, page=page
    )
    return json.dumps(result)


@mcp.tool()
async def get_question_details(question_id: int, site: str = "stackoverflow") -> str:
    """Fetch details for a Stack Exchange question ID."""
    details = await _se.get_question_details(question_id=question_id, site=site)
    return json.dumps(details)


@mcp.tool()
async def get_question_answers(
    question_id: int, site: str = "stackoverflow", pagesize: int = 3
) -> str:
    """Fetch top answers for a Stack Exchange question ID."""
    answers = await _se.get_question_answers(
        question_id=question_id, site=site, pagesize=pagesize
    )
    return json.dumps(answers)


if __name__ == "__main__":
    mcp.run()
