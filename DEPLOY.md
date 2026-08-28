# DEPLOY.md — TalentGraph AI

The overnight agent **did not deploy anything** (account creation, key entry, and clicking "Deploy" are human-only). This is the exact, copy-pasteable guide to ship it yourself: **Render** for the backend + Postgres, **Vercel** for the frontend.

> 🔴 **Human-only steps are marked.** Everything else (code, config, build) is already done.

---

## 0. Before you start
- Push the repo to GitHub first (the agent committed locally only):
  ```bash
  git push    # 🔴 human: review the commits, then push
  ```
- Have a **Gemini API key** ready (free): https://aistudio.google.com → "Get API key". Optional but enables live LLM rationales.

---

## 1. Backend + Postgres on Render  🔴 (account + deploy are human-only)

1. 🔴 Create a Render account → **New +** → **PostgreSQL**. Name it `talentgraph-db`, pick the free tier, create. Copy its **Internal Database URL**.
   - Convert it to async: change the scheme `postgresql://` → `postgresql+asyncpg://`.
2. 🔴 **New +** → **Web Service** → connect your GitHub repo.
   - **Root Directory:** `backend`
   - **Runtime:** Docker (uses `backend/Dockerfile`) — or Python: Build `pip install -r requirements.txt`, Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   - **Instance type:** at least 1 GB RAM (torch/sentence-transformers need headroom for the first build/seed).
3. 🔴 **Environment** → add variables:
   | Key | Value |
   |---|---|
   | `DATABASE_URL` | the `postgresql+asyncpg://…` URL from step 1 |
   | `SECRET_KEY` | a long random string (≥32 chars) |
   | `LLM_PROVIDER` | `gemini` \| `openai` \| `anthropic` |
   | `GEMINI_API_KEY` | your key (if `LLM_PROVIDER=gemini`; or leave blank + `TESTING=1` for grounded fallback) |
   | `GEMINI_MODEL` | `gemini-1.5-flash-8b` (optional) |
   | `OPENAI_API_KEY` | your key (only if `LLM_PROVIDER=openai`) |
   | `OPENAI_MODEL` | `gpt-4o-mini` (optional) |
   | `ANTHROPIC_API_KEY` | your key (only if `LLM_PROVIDER=anthropic`) |
   | `FRONTEND_URL` | your Vercel URL (fill in after step 2 of §2) |
   | `ENVIRONMENT` | `production` |
4. 🔴 **Create Web Service** (deploys). After it's live, run the migration + seed once from the Render **Shell**:
   ```bash
   alembic upgrade head
   python scripts/build_skill_graph.py   # (artifacts are committed; this refreshes them)
   python scripts/seed_data.py
   ```
5. Note the backend URL, e.g. `https://talentgraph-api.onrender.com`.

---

## 2. Frontend on Vercel  🔴 (account + deploy are human-only)

1. 🔴 Create a Vercel account → **Add New** → **Project** → import the repo.
   - **Root Directory:** `frontend`
   - Framework preset: **Vite**. Build: `npm run build`. Output: `dist`.
2. 🔴 **Environment Variables:**
   | Key | Value |
   |---|---|
   | `VITE_API_URL` | your Render backend URL from §1.5 |
   | `VITE_GOOGLE_CLIENT_ID` | optional (Google OAuth); leave as `placeholder` to use plain JWT login |
3. 🔴 **Deploy.** Copy the resulting URL and set it as `FRONTEND_URL` back on Render (§1.3) so CORS allows it; redeploy the backend.

---

## 3. Verify
- `GET https://<backend>/health` → `{"status":"ok", ...}`
- Open the Vercel URL → log in (`admin@talentgraph.ai` / `Admin123!` if you seeded) → Talent Graph / Career / Workforce should populate.

---

## Notes & gotchas
- **Self-hosted alternative (`docker-compose.prod.yml`)** — a single-origin
  topology instead of Render + Vercel. nginx serves the SPA and reverse-proxies
  `/api/` to the backend, so the frontend is built with `VITE_API_URL=/api`
  (passed as a **build arg**, not a runtime env var — Vite inlines
  `import.meta.env.*` at build time) and there is no cross-origin call and no
  CORS to configure. Override the build arg only if you put the API on a
  different host. The backend runs with `--proxy-headers` so per-IP rate limits
  see the real client and not the proxy.
- **First backend build is large** (torch CPU wheel). If the free instance OOMs during build, bump the instance size for the first deploy, then scale down.
- **Only `GEMINI_API_KEY` is a real secret.** Everything else has safe defaults; without a Gemini key the app still works with grounded deterministic rationales.
- **Never commit `.env`** — it's git-ignored. Set secrets in the Render/Vercel dashboards only.
- The embedding artifacts (`backend/app/talent/ontology/*.npy`/`*.json`) are committed, so the app works even if you skip the `build_skill_graph.py` step.
