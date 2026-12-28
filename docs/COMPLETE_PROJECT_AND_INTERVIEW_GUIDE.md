# Student Developer Discovery Platform — Complete Architecture, Codebase & Interview Guide

---

## 1. What We Built (Features Overview)

The **Student Developer Discovery Platform** (`DevDiscover`) is a full-stack web application with two core modules:

1. **Problem Discovery (`/problems`, `/problems/:id`)**:
   - Displays curated real-world software engineering challenges on the Homepage and default browse view (from **Weaviate Cloud**).
   - Supports live keyword search and multi-filter discovery (Domain, Difficulty, Source Platform, Technology, Date) powered in real time by **Hacker News**, **Stack Overflow (Stack Exchange)**, and **GitHub** via **MCP**.
   - Shows a dedicated Challenge Detail Page separating **Original Source Data** from **AI-Structured Challenge Guidance**, plus **RAG-based Similar Problems**.

2. **Open Source Hub (`/opensource`, `/opensource/repositories/:id`, `/opensource/issues/:id`)**:
   - Displays curated GitHub repositories and open contribution issues on the Homepage and default browse view.
   - Supports live repository search (with Programming Language & Activity filters) and live GitHub issue search (with Difficulty, Label, and Status filters) via **GitHub MCP tools**.
   - Shows Repository Detail Pages (README summary, languages, topics, `CONTRIBUTING.md` link) and Issue Detail Pages separating the **Original GitHub Issue** from the **AI Contribution Guide**.

---

## 2. End-to-End Request Flows (Frontend → Backend → External/DB)

### Flow A: Homepage & Default Browse (No Search / No Filters)
1. User opens `http://localhost:5173/` (`frontend/src/pages/Home.jsx`).
2. `Home.jsx` calls `fetchProblems()`, `fetchRepositories()`, and `fetchIssues()` in parallel from `frontend/src/services/*.js`.
3. Requests go through `frontend/src/services/api.js` (Axios instance with `VITE_API_BASE_URL=http://localhost:8000` and `45000ms` timeout).
4. FastAPI routes in `backend/app/api/problems.py`, `repositories.py`, and `issues.py` see **no search query (`q`) and no filter parameters**.
5. They check the in-memory `TTLCache` (`_home_cache`, 2-minute TTL in `backend/app/utils/helpers.py`).
6. On cache miss, `backend/app/services/weaviate_service.py` (`WeaviateService.list_records()`) fetches the curated records from **Weaviate Cloud** (`DiscoveryCatalog` collection, filtered by `record_type`).
7. **Zero Gemini calls and zero external API calls** happen here—making the homepage fast and reliable.

### Flow B: Live Search & Filtering (User Types a Query or Selects a Filter)
1. User types a query in `SearchBar.jsx` or selects a filter in `FilterPanel.jsx` (e.g., `Domain = Agentic AI` or `Technology = Python` on `Problems.jsx`, or `Language = Python` / `Label = good first issue` on `OpenSource.jsx`).
   - *Note*: Text inputs like `Technology` are debounced by `450ms` in `Problems.jsx` so typing doesn't spam the backend on every keystroke.
2. Axios sends `GET /api/problems?domain=Agentic+AI` or `GET /api/problems/search?q=...` (or `/api/repositories/search`, `/api/issues/search`) to FastAPI.
3. The FastAPI route detects active search/filter parameters and delegates to `backend/app/services/live_search_service.py` (`LiveMCPSearchService`).
4. **Does filtering/searching call Gemini?**
   - **No.** Searching and filtering go **directly to the MCP tools** (and `TTLCache`), **not** through Gemini middleware. Calling Gemini on every search or filter click would add latency and exhaust free-tier API quotas.
5. `LiveMCPSearchService` checks its 5-minute `search_cache`. On a cache miss:
   - Calls `MCPOrchestrator.call_tool()` in `backend/app/mcp/orchestrator.py`.
   - For Problem Discovery, Hacker News (`app.mcp.hackernews_tools`) and Stack Exchange (`app.mcp.stackexchange_tools`) MCP servers are invoked **in parallel** using `asyncio.gather(...)`.
   - For Open Source Hub, GitHub (`app.mcp.github_tools`) is invoked.
6. Each MCP server spawns via `stdio` (`StdioServerParameters` + `ClientSession`) and delegates the actual HTTP request to `backend/app/services/hackernews_service.py`, `stackexchange_service.py`, or `github_service.py`.
7. `LiveMCPSearchService` normalizes the results, **deduplicates** them by normalized URL and title (preventing repeated items), stores each item in `record_cache` (15-minute TTL) under a URL-safe ID (`live-hn-...`, `live-se-...`, `live-gh-repo-...`, `live-gh-issue-...`), and returns them to React.
8. **Nothing from live search/filtering is saved into Weaviate Cloud.**

### Flow C: Opening a Detail Page (`/problems/:id`, `/opensource/repositories/:id`, `/opensource/issues/:id`)
1. React Router loads `ProblemDetails.jsx`, `RepositoryDetails.jsx`, or `IssueDetails.jsx`.
2. The page calls `GET /api/problems/{id}`, `GET /api/repositories/{id}`, or `GET /api/issues/{id}`.
3. If the ID is a `live-...` ID:
   - Backend checks `LiveMCPSearchService.record_cache`.
   - For a live GitHub repository, `get_live_repository_details()` enriches languages, README, and `CONTRIBUTING.md` on-demand via MCP if not already fetched.
   - For a live GitHub issue, `get_live_issue_details()` calls `GeminiService.explain_issue()` **on-demand** (if `GEMINI_API_KEY` is set and no explanation is cached yet) and caches it in `record_cache`.
4. If the ID is a Weaviate UUID:
   - Backend fetches the stored record directly from `WeaviateService.get_by_id()`.
   - On `ProblemDetails.jsx`, `GET /api/problems/{id}/similar` also calls `RAGService` to embed the problem (`intfloat/multilingual-e5-small`), retrieve top-k similar challenges from Weaviate, and ask Gemini for a grounded comparison.

---

## 3. Where Gemini Is Used vs. Not Used

| Task | Uses Gemini? | Why |
|---|---|---|
| Homepage & default browse | **No** | Instant reads from Weaviate DB + `TTLCache`. |
| Search bar & Filter dropdowns | **No** | Goes directly to MCP servers + `TTLCache` for speed (~4s) and quota safety. |
| Background/manual collection (`CollectionService`) | **Yes** | Classifies domain/difficulty, generates structured project challenges (`ProblemChallengeAIOutput`), repo summaries (`RepositoryAISummary`), and 9-part issue guides (`IssueAIExplanation`) using Pydantic JSON schemas. |
| Opening a live GitHub Issue detail page (if uncached) | **Yes (on-demand)** | Generates & caches the structured student contribution guide once for that issue. |
| Similar Problems comparison (`/api/problems/{id}/similar`) | **Yes (RAG)** | Compares the target problem against retrieved Weaviate evidence without claiming absolute novelty. |

---

## 4. Complete Folder & File Reference

### Backend (`backend/`)
- `backend/.env` & `backend/.env.example`: Environment variables (`GEMINI_API_KEY`, `GEMINI_MODEL`, `GITHUB_TOKEN`, `WEAVIATE_URL`, `WEAVIATE_API_KEY`, `STACKEXCHANGE_KEY`, `EMBEDDING_MODEL`, `ENABLE_SCHEDULER`, `ADMIN_API_KEY`).
- `backend/requirements.txt`: Python dependencies (`fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`, `weaviate-client`, `sentence-transformers`, `google-genai`, `mcp`, `apscheduler`, `pytest`).
- `backend/app/main.py`: FastAPI entrypoint, CORS middleware, lifespan (connects Weaviate, starts/stops APScheduler), global exception handlers, and router registration.
- `backend/app/config.py`: `Settings` (`pydantic-settings`) and structured stdout logging.
- `backend/app/api/`:
  - `health.py`: `GET /api/health`, `/api/health/database`, `/api/health/sources`.
  - `problems.py`: `GET /api/problems`, `/api/problems/search`, `/api/problems/{id}`, `/api/problems/{id}/similar`.
  - `repositories.py`: `GET /api/repositories`, `/api/repositories/search`, `/api/repositories/{id}`.
  - `issues.py`: `GET /api/issues`, `/api/issues/search`, `/api/issues/{id}`.
  - `collection.py`: `POST /api/collection/run` (protected by `X-Admin-Key`), `GET /api/collection/status`.
- `backend/app/schemas/`: Pydantic v2 request/response and Gemini structured output models (`problem.py`, `repository.py`, `issue.py`).
- `backend/app/services/`:
  - `github_service.py`: Async `httpx` client for GitHub REST API (repos, README, languages, `CONTRIBUTING.md`, repo issues, global issue search).
  - `hackernews_service.py`: Async `httpx` client for Hacker News Firebase + Algolia Search APIs (no key required).
  - `stackexchange_service.py`: Async `httpx` client for Stack Exchange v2.3 API (works with or without `STACKEXCHANGE_KEY`, respects `backoff`).
  - `weaviate_service.py`: Weaviate Cloud v4 client managing `DiscoveryCatalog` (`hfresh` cosine index, `record_type` partitioning, `content_hash` + UUIDv5 deduplication, CRUD, `near_vector` search).
  - `embedding_service.py`: Local `intfloat/multilingual-e5-small` via `sentence-transformers` (384 dims, L2-normalized, `passage:`/`query:` prefixes, SHA-256 cache).
  - `gemini_service.py`: `google-genai` wrapper with structured JSON output, Pydantic validation, and retry backoff on `503`/`429`.
  - `rag_service.py`: Retrieves top-k similar records from Weaviate and builds bounded evidence context for Gemini.
  - `collection_service.py`: End-to-end collection pipeline (MCP → clean → dedup → Gemini → embeddings → Weaviate).
  - `live_search_service.py`: Real-time search & filtering via parallel MCP calls + `TTLCache` + deduplication.
- `backend/app/mcp/`:
  - `github_tools.py`, `hackernews_tools.py`, `stackexchange_tools.py`: Official Python `mcp` SDK (`MCPServer`) exposing typed tools over `stdio`.
  - `orchestrator.py`: `MCPOrchestrator` connecting to MCP servers via `stdio_client` + `ClientSession`, isolating per-source failures.
- `backend/app/utils/`:
  - `cleaning.py`: HTML stripping, truncation, spam/off-topic filtering.
  - `deduplication.py`: SHA-256 `compute_content_hash()` and `deduplicate_by_key()`.
  - `helpers.py`: UTC timestamp helpers, URL validation, and `TTLCache`.
- `backend/app/workers/scheduler.py`: `APScheduler` (`AsyncIOScheduler`) controlled by `ENABLE_SCHEDULER` (currently `false` to preserve your existing DB catalog).
- `backend/tests/`: Automated `pytest` suite (`test_utils_and_api.py`, `test_weaviate_and_embeddings.py`, `test_sources_and_mcp.py`, `test_pipeline_and_gemini.py`).

### Frontend (`frontend/`)
- `frontend/src/main.jsx` & `App.jsx`: React root + React Router routes (`/`, `/problems`, `/problems/:id`, `/opensource`, `/opensource/repositories/:id`, `/opensource/issues/:id`).
- `frontend/src/services/`: `api.js` (Axios base config), `problemService.js`, `repositoryService.js`, `issueService.js`.
- `frontend/src/utils/formatters.js`: Date formatting, difficulty badge helpers, safe JSON parsing for `ai_explanation`, and user-friendly Axios error messages.
- `frontend/src/components/`: `Navbar.jsx`, `Footer.jsx`, `SearchBar.jsx`, `FilterPanel.jsx`, `Loading.jsx`, `EmptyState.jsx`, `ErrorMessage.jsx`.
- `frontend/src/pages/`: `Home.jsx`, `Problems.jsx`, `ProblemDetails.jsx`, `OpenSource.jsx`, `RepositoryDetails.jsx`, `IssueDetails.jsx`.
- `frontend/src/styles/`: `global.css`, `navbar.css`, `cards.css`, `pages.css`.

---

## 5. Deep Dive: Key Concepts (MCP, Weaviate, Embeddings, RAG)

- **MCP (`mcp==2.4.1`)**:
  - **What it is**: A standardized client-server protocol for tool access (not an AI model).
  - **Transport**: `stdio` (`StdioServerParameters` spawns `python -m app.mcp.<server>` and communicates over stdin/stdout JSON-RPC via `ClientSession`).
  - **Why separate from `services/*_service.py`?**: `*_service.py` handles raw HTTP, auth headers, and rate limits; `*_tools.py` exposes clean, typed MCP tool interfaces; `MCPOrchestrator` discovers (`list_tools`) and invokes (`call_tool`) them uniformly.
- **Weaviate Cloud Single-Collection Design**:
  - Free Weaviate Cloud clusters enforce a **1-collection limit** (`429 USAGE_LIMIT_EXCEEDED` if creating a 2nd collection) and require `hfresh` vector indexing.
  - Solution: All three logical types (`ProblemChallenge`, `Repository`, `ContributionIssue`) live in `DiscoveryCatalog` with a `record_type` discriminator property, keeping the architecture clean without adding another database.
- **Embeddings (`intfloat/multilingual-e5-small`)**:
  - Asymmetric retrieval model (384 dimensions): requires `"passage: ..."` when indexing documents and `"query: ..."` when embedding search queries. Vectors are L2-normalized for cosine similarity.

---

## 6. Interview Preparation (Medium to Advanced Q&A)

### Medium-Level Questions
1. **Why did you use MCP instead of calling GitHub/HN/Stack Exchange directly in your FastAPI routes?**
   - *Answer*: MCP decouples external data sources from orchestration and API routes. Each source runs as an independent `MCPServer` exposing typed tools, so `MCPOrchestrator` can invoke them uniformly, isolate failures (if GitHub hits a rate limit, HN and Stack Exchange still succeed), and reuse the same tools across both background collection and live search.
2. **How do you prevent duplicate records in both your database and live search?**
   - *Answer*: In Weaviate, we compute a deterministic SHA-256 `content_hash` and a deterministic `UUIDv5` (`generate_uuid5(f"{record_type}:{key}")`), checking `exists_by_content_hash()` before inserting. In live MCP search, we deduplicate across sources using normalized URL and normalized title sets (`seen_urls`, `seen_titles`) before returning results.
3. **Why do you not call Gemini on every homepage load or search query?**
   - *Answer*: Calling an LLM on every read adds 1–3+ seconds of latency and quickly exhausts free-tier RPM/RPD quotas. Instead, homepage data is pre-processed and served from Weaviate + `TTLCache`, and live search/filters hit MCP directly with `TTLCache`. Gemini is reserved for offline/manual enrichment, on-demand issue guides, and RAG comparisons.
4. **Why does `intfloat/multilingual-e5-small` require `passage:` and `query:` prefixes?**
   - *Answer*: E5 models are trained for asymmetric retrieval where short queries and longer passages live in slightly different parts of the embedding space unless prefixed. Omitting the prefixes degrades cosine similarity ranking.

### Advanced-Level Questions
5. **What real-world database constraint did you hit with Weaviate Cloud, and how did you solve it without adding PostgreSQL?**
   - *Answer*: Weaviate Cloud's free sandbox cluster enforces a limit of 1 collection per instance and requires the `hfresh` vector index. Rather than introducing a second database, I implemented a **Single-Collection Multi-Type Pattern** (`DiscoveryCatalog`) using a `record_type` property and `_combine_filters()` in `WeaviateService` to scope every query, update, delete, and `near_vector` search to its logical collection.
6. **You hit a `15000ms` timeout during live MCP filtering. What caused it and how did you optimize it?**
   - *Answer*: `LiveMCPSearchService` initially invoked the Hacker News and Stack Exchange MCP servers sequentially, and each `stdio_client` call spawns a Python subprocess (~3–4s startup + HTTP latency), totaling >15s. I parallelized the MCP calls with `asyncio.gather()`, added a 5-minute `TTLCache`, debounced text filter inputs (`450ms`) on the frontend, and increased Axios timeout to `45000ms`.
   - *Follow-up (Trade-off)*: What is the next optimization if traffic grows? *Answer*: Replace per-call `stdio` subprocess spawning with persistent long-lived MCP server sessions (or HTTP/SSE MCP transport) so subprocess startup overhead drops to 0ms.
7. **How do you prevent Gemini from hallucinating file paths or falsely claiming a project idea is novel?**
   - *Answer*: Two safeguards: (1) All Gemini outputs use `response_mime_type="application/json"` with strict `response_schema` Pydantic models (`ProblemChallengeAIOutput`, `IssueAIExplanation`) so malformed outputs are rejected; (2) Prompts explicitly constrain Gemini to cite only retrieved README/issue text or retrieved Weaviate RAG evidence, and the UI visually separates **Original Source Data** from **AI-Generated Guidance**.
8. **How do you handle transient external API failures and rate limits?**
   - *Answer*: `GitHubService` monitors `X-RateLimit-Remaining` and raises clear errors on `403`/`429`; `StackExchangeService` honors the API's `backoff` field; `GeminiService` implements exponential backoff retries on `503 UNAVAILABLE` and `429`; and `MCPOrchestrator` catches per-source exceptions independently so partial results are still returned.
