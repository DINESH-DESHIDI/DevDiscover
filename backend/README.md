# Student Developer Discovery Platform — Backend

A modular monolithic **FastAPI** backend that discovers real-world software engineering problems (Hacker News, Stack Exchange) and student-friendly open-source opportunities (GitHub), enriches them with **Google Gemini** and local **Sentence Transformers** embeddings (`intfloat/multilingual-e5-small`), and persists them in **Weaviate Cloud**.

## Setup & Installation

1. **Create and activate a virtual environment** (from `backend/`):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Configure environment variables**:
   Copy `.env.example` to `.env` and fill in your keys:
   - `WEAVIATE_URL` and `WEAVIATE_API_KEY` (Weaviate Cloud)
   - `GEMINI_API_KEY` and `GEMINI_MODEL` (Google AI Studio)
   - `GITHUB_TOKEN` (GitHub fine-grained read-only personal access token)
   - `ADMIN_API_KEY` (secret for `POST /api/collection/run`)
   - `STACKEXCHANGE_KEY` (optional; Stack Exchange and Hacker News work automatically without keys)

## Running the Backend
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open Swagger UI at: `http://localhost:8000/docs`

## Running Tests
```powershell
pytest -v
```

## Troubleshooting
- **Weaviate 429 Collection Limit**: Free Weaviate Cloud clusters allow 1 collection. This backend automatically uses a single `DiscoveryCatalog` collection partitioned by `record_type`.
- **`POST /api/collection/run` returns 403**: Set `ADMIN_API_KEY` in `.env` and pass it in the `X-Admin-Key` header.
