# Backend REST API Documentation

Interactive Swagger/OpenAPI docs are available at `http://localhost:8000/docs` when running the server.

## Health Endpoints
- `GET /api/health` — Returns app status, version, and any missing recommended credentials.
- `GET /api/health/database` — Tests live connectivity to Weaviate Cloud and `DiscoveryCatalog`.
- `GET /api/health/sources` — Reports readiness of Hacker News, Stack Exchange, GitHub, and Gemini.

## Problem Discovery
- `GET /api/problems` — List stored project challenges. Query params: `domain`, `difficulty`, `source_platform`, `technology`, `date_from`, `limit`, `offset`.
- `GET /api/problems/search` — Semantic vector search (`q`, `domain`, `difficulty`, `source_platform`, `limit`, `offset`).
- `GET /api/problems/{id}` — Retrieve a single project challenge by UUID.
- `GET /api/problems/{id}/similar` — Retrieve semantically similar challenges + grounded RAG comparison.

## Open Source Discovery
- `GET /api/repositories` — List stored GitHub repositories (`language`, `limit`, `offset`).
- `GET /api/repositories/search` — Semantic search over repositories (`q`, `language`, `limit`, `offset`).
- `GET /api/repositories/{id}` — Retrieve a single repository by UUID.
- `GET /api/issues` — List stored open-source issues (`difficulty`, `status`, `label`, `limit`, `offset`).
- `GET /api/issues/search` — Semantic search over issues (`q`, `difficulty`, `status`, `label`, `limit`, `offset`).
- `GET /api/issues/{id}` — Retrieve a single issue and its cached `ai_explanation` by UUID.

## Collection Management
- `POST /api/collection/run` — Trigger background collection manually. Requires `X-Admin-Key` header matching `ADMIN_API_KEY` in `backend/.env`.
- `GET /api/collection/status` — Returns `is_running`, `last_run_at`, and `last_summary`.
