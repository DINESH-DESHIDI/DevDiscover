# DevDiscover
An AI-powered platform for discovering real-world software challenges and open-source contribution opportunities.


# System Architecture

## 1. Overview
The **Student Developer Discovery Platform** backend is a **modular monolithic FastAPI application**. It collects real-world engineering problems (Hacker News, Stack Exchange) and open-source contribution opportunities (GitHub), processes them with **Google Gemini** and local **Sentence Transformers** embeddings, and stores both structured records and vectors in **Weaviate Cloud**.

## 2. Layered Design
```
External APIs (GitHub, Hacker News, Stack Exchange)
        │
        ▼
MCP Source Layer (Official Python MCP SDK over stdio)
  - app/mcp/github_tools.py
  - app/mcp/hackernews_tools.py
  - app/mcp/stackexchange_tools.py
  - app/mcp/orchestrator.py
        │
        ▼
Collection & Cleaning Layer
  - app/services/collection_service.py
  - app/utils/cleaning.py, deduplication.py, helpers.py
        │
        ├──► Gemini Service (app/services/gemini_service.py)
        ├──► Embedding Service (app/services/embedding_service.py)
        └──► RAG Service (app/services/rag_service.py)
        │
        ▼
Weaviate Cloud (app/services/weaviate_service.py -> DiscoveryCatalog)
        │
        ▼
FastAPI REST API (app/api/*.py) + APScheduler (app/workers/scheduler.py)
```

## 3. Why This Architecture?
- **Minimal infrastructure**: No PostgreSQL, Redis, Kafka, or Celery. Weaviate Cloud stores both structured metadata and vectors, and `APScheduler` handles periodic jobs inside the FastAPI process.
- **Separation of concerns**: External HTTP calls (`services/*_service.py`), MCP tool wrappers (`mcp/*_tools.py`), AI reasoning (`gemini_service.py`), and HTTP routes (`api/*.py`) are cleanly separated.
- **Fast, zero-AI reads**: Student browse and search requests read directly from Weaviate Cloud without calling Gemini.

