# AI, Embeddings, Semantic Search, and RAG

## 1. Local Embeddings (`app/services/embedding_service.py`)
- **Model**: `intfloat/multilingual-e5-small` via `sentence-transformers` (384 dimensions, runs locally on CPU at $0 API cost).
- **E5 Prefixes**:
  - `embed_passage(text)` prepends `"passage: "` for indexed documents.
  - `embed_query(query)` prepends `"query: "` for search queries.
- **Normalization & Validation**: Vectors are L2-normalized (`norm = 1.0`) and checked for exact `384`-dim length before Weaviate insertion.
- **Caching**: An in-memory SHA-256 cache avoids re-encoding identical text.

## 2. Gemini Integration (`app/services/gemini_service.py`)
- Uses the official `google-genai` SDK with `GEMINI_API_KEY` and `GEMINI_MODEL` (configured in `.env`).
- **Structured JSON Output**: Responses are validated against Pydantic schemas (`ProblemChallengeAIOutput`, `RepositoryAISummary`, `IssueAIExplanation`).
- **Guardrails**:
  - Never invent repository file paths or claim an idea is completely novel.
  - Never called on normal homepage loads or search queries—only during background collection or explicit RAG comparison (`GET /api/problems/{id}/similar`).

## 3. RAG Workflow (`app/services/rag_service.py`)
1. Receive a problem ID or query.
2. Embed the query (`query: ...`).
3. Retrieve top-k semantically similar records from Weaviate (`near_vector`).
4. Build a bounded context containing only the retrieved titles, summaries, and source URLs.
5. Ask Gemini to compare the problems strictly from the retrieved evidence.
