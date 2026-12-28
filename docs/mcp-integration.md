# MCP Integration

## 1. What is MCP in This Project?
**Model Context Protocol (MCP)** is a standardized tool-access protocol—**not** an AI model. It separates external API logic from the orchestrator so data sources expose uniform, typed tools.

## 2. MCP Servers (Official Python MCP SDK)
Each source has its own `FastMCP` server module:
- `app/mcp/github_tools.py`:
  - `search_repositories`, `get_repository_details`, `get_repository_readme`, `get_repository_languages`, `get_contribution_guidelines`, `search_repository_issues`, `get_issue_details`
- `app/mcp/hackernews_tools.py`:
  - `get_top_stories`, `get_new_stories`, `get_story_details`, `search_relevant_discussions`
- `app/mcp/stackexchange_tools.py`:
  - `search_questions`, `get_question_details`, `get_question_answers`

Each server delegates HTTP work to `app/services/github_service.py`, `hackernews_service.py`, and `stackexchange_service.py`.

## 3. Central Orchestrator (`app/mcp/orchestrator.py`)
`MCPOrchestrator` connects to each MCP server over `stdio` using `mcp.client.stdio.stdio_client` and `mcp.ClientSession`:
1. Selects the required source server and tool.
2. Invokes `session.call_tool(tool_name, arguments)`.
3. Parses and normalizes the JSON response.
4. Catches per-source exceptions so a failure in one source (e.g. GitHub rate limit) does not block Hacker News or Stack Exchange.
