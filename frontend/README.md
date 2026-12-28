# Student Developer Discovery Platform — Frontend

A clean, responsive React + Vite web application for discovering real-world software engineering project challenges and open-source GitHub contribution opportunities.

## 1. Installation
From `frontend/`:
```powershell
npm install
```

## 2. Environment Configuration
Copy `.env.example` to `.env` and set your backend URL:
```env
VITE_API_BASE_URL=http://localhost:8000
```
Never store API keys or secrets in frontend `.env` files.

## 3. Running the Development Server
```powershell
npm run dev
```
Open `http://localhost:5173` in your browser.

## 4. Routing
- `/` — Homepage (hero, feature overview, recently discovered challenges, repositories, and issues)
- `/problems` — Problem Discovery (semantic search, filters, pagination)
- `/problems/:id` — Challenge Detail Page (original source vs. AI-structured challenge + RAG similar problems)
- `/opensource` — Open Source Hub (Repositories & Contribution Issues tabs, search, filters, pagination)
- `/opensource/repositories/:id` — Repository Detail Page
- `/opensource/issues/:id` — Issue Detail Page (original GitHub issue vs. AI contribution guide)

## 5. API Services
Centralized Axios configuration in `src/services/api.js` powers `problemService.js`, `repositoryService.js`, and `issueService.js`, matching the FastAPI backend endpoints (`/api/problems`, `/api/repositories`, `/api/issues`, `/api/health`).

## 6. Production Build
```powershell
npm run build
```

## 7. Troubleshooting
- **Cannot connect to the backend API**: Ensure the FastAPI backend is running on `http://localhost:8000` and `CORS` allows `http://localhost:5173`.
- **Empty lists on first run**: Run a collection cycle on the backend so Weaviate Cloud has stored records.
