# Data Collection & Search Workflows

## 1. Problem Discovery Workflow
1. `APScheduler` (or a protected `POST /api/collection/run`) triggers `CollectionService.run_problem_discovery()`.
2. `MCPOrchestrator` invokes `hackernews_tools` (`search_relevant_discussions`) and `stackexchange_tools` (`search_questions`) via the official MCP `stdio` protocol.
3. Each source is handled independently—if one fails, the other still completes.
4. `cleaning.py` strips HTML, filters spam/non-engineering threads, and validates URLs.
5. `deduplication.py` computes a deterministic `content_hash` and skips records already in Weaviate.
6. If `GEMINI_API_KEY` is configured, `GeminiService.analyze_problem()` classifies the domain, estimates difficulty, and generates a structured project challenge (or stores a clean raw fallback if Gemini is unavailable).
7. `EmbeddingService.embed_passage()` generates a normalized 384-dim vector (`passage: ...`).
8. `WeaviateService.insert_record()` persists the challenge and vector in `DiscoveryCatalog` (`record_type="ProblemChallenge"`).

## 2. Open Source Discovery Workflow
1. `MCPOrchestrator` invokes `github_tools` (`search_repositories`, `get_repository_languages`, `get_repository_readme`, `get_contribution_guidelines`, `search_repository_issues`).
2. `CollectionService.run_open_source_discovery()` deduplicates repositories and issues by `content_hash`.
3. `GeminiService` summarizes each repository and generates a 9-part contribution guide for each issue grounded strictly in the retrieved README and issue text.
4. `EmbeddingService.embed_passage()` embeds each repository and issue, and `WeaviateService` stores them in `DiscoveryCatalog` (`record_type="Repository"` and `"ContributionIssue"`).

## 3. Student Search Workflow
1. Student sends a request to `GET /api/problems/search?q=...`, `GET /api/repositories/search?q=...`, or `GET /api/issues/search?q=...`.
2. FastAPI validates query parameters and filters.
3. `EmbeddingService.embed_query()` embeds the query with the `"query: "` prefix.
4. `WeaviateService.semantic_search()` runs cosine `near_vector` search with metadata filters and pagination.
5. Stored records are returned immediately—**no Gemini call is made during search**.
