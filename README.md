# DevDiscover — Student Developer Discovery Platform

An AI-powered, evidence-based web platform helping students discover **real-world software engineering project challenges** (from Hacker News & Stack Overflow) and **open-source GitHub contribution opportunities** using **FastAPI**, **MCP (Model Context Protocol)**, **Weaviate Cloud**, **Sentence Transformers**, **Google Gemini**, and **React + Vite**.

---

## Project Structure

```text
DevDiscover/
├── backend/                 # FastAPI + MCP + Weaviate + Gemini + Sentence Transformers
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # React + Vite + React Router + Axios
│   ├── vercel.json          # SPA rewrite rules for Vercel
│   └── .env.example
├── docs/                    # Architecture, workflow, MCP, RAG, API & interview guides
└── render.yaml              # Render deployment blueprint (Backend + Frontend)
```

---

## Local Development

### 1. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Fill in WEAVIATE_URL, WEAVIATE_API_KEY, GEMINI_API_KEY, GITHUB_TOKEN, ADMIN_API_KEY
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

---

## Production Deployment Guide (Free-Tier Friendly)

### Step 1: Database (Weaviate Cloud)
- Your **Weaviate Cloud** cluster stores curated homepage records in `DiscoveryCatalog`.
- Keep `WEAVIATE_URL` and `WEAVIATE_API_KEY` ready for backend environment variables.

### Step 2: Deploy Backend (Render / Railway / Docker)
1. Connect this GitHub repository to **Render** (using `backend` as Root Directory, or using `render.yaml`) or **Railway** (using `backend/Dockerfile`).
2. Set the following **Backend Environment Variables**:
   - `ENVIRONMENT=production`
   - `WEAVIATE_URL=...`
   - `WEAVIATE_API_KEY=...`
   - `GEMINI_API_KEY=...`
   - `GEMINI_MODEL=gemini-2.5-flash`
   - `GITHUB_TOKEN=...` *(fine-grained, read-only public repositories)*
   - `STACKEXCHANGE_KEY=...` *(optional)*
   - `ADMIN_API_KEY=...` *(strong secret for `POST /api/collection/run`)*
   - `ENABLE_SCHEDULER=false` *(keep `false` if you don't want automatic DB additions)*
   - `CORS_ORIGINS=https://your-frontend-domain.vercel.app` *(update after deploying frontend)*
3. Verify `https://<your-backend-url>/api/health` returns `{"status": "ok"}`.

### Step 3: Deploy Frontend (Vercel / Render Static)
1. Import this GitHub repository in **Vercel** with Root Directory set to `frontend`.
2. `frontend/vercel.json` is already included so client-side routes (`/problems`, `/opensource`, etc.) work on page refresh.
3. Set **Frontend Environment Variable**:
   - `VITE_API_BASE_URL=https://<your-backend-url>` *(no trailing slash)*
4. Deploy, copy your live Vercel URL, and add it to `CORS_ORIGINS` on your backend!

---

## Security Checklist
- Never commit `.env` files (already excluded in `.gitignore`).
- `POST /api/collection/run` is protected by timing-safe `X-Admin-Key` verification (`ADMIN_API_KEY`).
- `CORS_ORIGINS` restricts which frontend domains can call the backend API.
- Security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) are enabled in FastAPI.
