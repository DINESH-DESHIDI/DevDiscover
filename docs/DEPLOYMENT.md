# Deployment Guide (Backend + Frontend)

## 1. Security Checklist Before Deploying
- Never commit `.env`, `backend/.env`, or `frontend/.env` (all ignored in `.gitignore`).
- Set `ENVIRONMENT=production` on your deployed backend.
- Set `CORS_ORIGINS` on the backend to your exact deployed frontend URL(s), e.g. `https://devdiscover.vercel.app`.
- Set a strong `ADMIN_API_KEY` on the backend so `POST /api/collection/run` stays protected.
- Keep `ENABLE_SCHEDULER=false` if you want to preserve your curated Weaviate catalog without automatic background additions.

---

## 2. Deploy Frontend to Vercel (Free Tier)
1. Import your GitHub repository (`DINESH-DESHIDI/DevDiscover`) in [Vercel](https://vercel.com).
2. Set **Root Directory** to `frontend`.
3. **Build Command**: `npm run build` | **Output Directory**: `dist`.
4. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://<your-deployed-backend-url>` (no trailing slash).
5. `frontend/vercel.json` is already configured so React Router paths (`/problems`, `/opensource`, etc.) work on page refresh.

---

## 3. Deploy Backend (Docker — Render / Railway / Fly.io)
A production `backend/Dockerfile` (non-root `appuser`), `backend/.dockerignore`, and `render.yaml` Blueprint are included.

### Important Note on Free-Tier RAM
Because `sentence-transformers` + `torch` + `intfloat/multilingual-e5-small` requires ~1–1.5 GB RAM when loaded, free 512 MB containers (like Render Free) may run out of memory if `RAGService` or `CollectionService` loads the embedding model.
- **Recommended free/student options**:
  - **Hugging Face Spaces (Docker, 16 GB RAM Free)** — ideal for running FastAPI + `sentence-transformers` completely free.
  - **Railway / Render Starter (2 GB+ RAM)** or a **free-tier Cloud VM** (Oracle Cloud Always Free ARM VM / AWS EC2).

### Required Backend Environment Variables
- `ENVIRONMENT=production`
- `CORS_ORIGINS=https://<your-frontend-domain>`
- `WEAVIATE_URL=<your-weaviate-cloud-url>`
- `WEAVIATE_API_KEY=<your-weaviate-key>`
- `GEMINI_API_KEY=<your-gemini-key>`
- `GEMINI_MODEL=gemini-2.5-flash`
- `GITHUB_TOKEN=<your-read-only-github-token>`
- `STACKEXCHANGE_KEY=<optional>`
- `ADMIN_API_KEY=<strong-random-secret>`
- `ENABLE_SCHEDULER=false`
