# CODEBASE_MAP.md — TalentGraph AI

Map of the repo produced in Phase 0 so later phases don't re-explore. Source project:
`Smart-Resume-Analyzer-AI-Powered-Multi-Agent-Platform`, flattened to repo root.

**Stack:** FastAPI (async) + SQLAlchemy 2.0 async + asyncpg/Postgres · React 18 + Vite + Tailwind + Zustand + Recharts · Gemini (`gemini-1.5-flash-8b`) for LLM feedback · Alembic migrations · Docker Compose.

---

## Top-level layout
```
backend/            FastAPI app, agents, models, alembic, tests, scripts
frontend/           React + Vite SPA
docker-compose.yml  postgres + redis + backend(uvicorn --reload) + frontend(vite)
docker-compose.prod.yml
Makefile            install/dev/migrate/test/seed/lint targets
.env.example        env template (root); backend/.env.example mirrors it
```

---

## Backend (`backend/app`)

### Entry / infra
- `main.py` — FastAPI app. Lifespan creates upload dir + `Base.metadata.create_all` (tables auto-created on boot — so new models appear without manual migration in dev). CORS, X-Request-ID middleware, global exception handlers, `GET /health` (returns `{"status":"ok", db_connected, version, timestamp}`). Routers mounted: `/auth /resume /analysis /job /admin`.
- `config.py` — `Settings(BaseSettings)` singleton from `.env`. Has `GEMINI_API_KEY`, `OPENAI_API_KEY`, `DATABASE_URL`, JWT, OAuth, `FRONTEND_URL`, etc. **No TESTING flag yet** (add one). No `LLM_PROVIDER` yet (add one).
- `database.py` — async engine (pool 10/+20, pre_ping), `async_sessionmaker`, `get_db()` FastAPI dependency (commit/rollback), `Base` (DeclarativeBase), `check_db_health()`.
- `dependencies.py` — `oauth2_scheme`, `get_current_user(token, db)` (JWT decode → user), `require_admin`, `get_current_active_user`.
- `utils/security.py` — bcrypt hash/verify, JWT access (exp=30m) + refresh (7d) tokens.
- `utils/exceptions.py` — `NotFoundError`/`ConflictError`/`ForbiddenError`/… + domain exceptions (`ResumeNotFoundError`, `AgentPipelineError`, …).

### Agents (`app/agents/`) — all deterministic except Feedback
Base: `base_agent.py` → `BaseAgent` (abstract `async process()`, public `async execute()` returns `AgentResult{agent_name, success, output, error, execution_ms}`). Pipeline: `pipeline.py` → `AgentPipeline.run(file_path, job_description, resume_id) -> PipelineResult` runs 5 stages sequentially.

| Agent | In keys | Out keys | LLM? | Data source |
|---|---|---|---|---|
| `parser_agent` | `file_path` | `raw_text, sections, page_count, word_count` | no | pdfplumber + regex sections |
| `skill_analyzer_agent` | `text, job_description?` | `present_skills, missing_skills, skill_scores, recommended_skills, skills_section_quality` | no | **hardcoded `KNOWN_SKILLS` (200+)**; score = freq 60% + position 40% |
| `ats_evaluator_agent` | `text, sections, skills` | `total_score, ats_score, component_scores{objectives≤25,skills≤25,projects≤25,formatting≤15,experience≤10}, strengths, improvements, missing_sections, keyword_density` | no | rubric scoring |
| `career_prediction_agent` | `present_skills, experience_text` | `predictions(top3), all_career_scores, career_growth_path` | no | **hardcoded `CAREER_SKILL_MAP` (22 roles)**; conf = overlap 70% + exp 20% + bonus 10% |
| `feedback_agent` | `resume_text, scores, missing_skills, present_skills?, career_predictions, …` | `summary_feedback, detailed_suggestions, tone_analysis, estimated_improvement, source` | **YES (lazy)** | `genai.configure(api_key=settings.GEMINI_API_KEY); GenerativeModel("gemini-1.5-flash-8b")`; **empty key → ValueError → rule-based fallback** |

> These deterministic functions become the **tools** the LangGraph nodes call (Phase 5). Reuse `KNOWN_SKILLS` & `CAREER_SKILL_MAP` as seed inputs but the new ontology (Phase 1) is the richer data layer.

### Routers (auth dep = `Depends(get_current_user)` unless noted)
- `/auth`: `POST /register`(201), `POST /login`(OAuth2 form), `POST /login/json`, `POST /google-login`, `POST /refresh`, `GET /me`, `POST /logout`.
- `/resume`: `POST /upload`(PDF→201), `GET /`, `GET /{id}`, `DELETE /{id}`(204). Files saved to `./uploads/{user_id}/{uuid}_{name}`.
- `/analysis`: `POST /run`{resume_id, job_id?}(200, synchronous — the pipeline is awaited inline) → `AnalysisService.analyze` → `AgentPipeline.run` → map to `AnalysisResult` → save. `GET /result/{id}`, `GET /my`.
- `/job`: `POST /submit`, `GET /`, `DELETE /{id}`.
- `/admin` (require_admin): `GET /analytics`, `GET /users?skip&limit`, `GET /analyses`.

### Models (`app/models/`, `Base` from `app.database`)
- `users`: id(UUID PK), email(uniq), password_hash?, full_name, role(Enum user/admin), is_active, google_id?, timestamps. → resumes (cascade).
- `resumes`: id, user_id FK, original_filename, file_path, file_size_bytes, extracted_text?, uploaded_at.
- `job_descriptions`: id, user_id FK, title, description_text, company?, created_at.
- `analysis_results`: scores (resume_score, ats_score 0-100, ai_confidence 0-1), component scores, **`present_skills`/`missing_skills` = Postgres `ARRAY(String)`** ⚠️ (not SQLite-portable), JSON cols (recommended_skills, recommended_courses, career_predictions, keyword_heatmap), strengths/improvements ARRAY, ai_feedback_text, agent_pipeline_log JSON.

> ⚠️ Existing models use Postgres `ARRAY` → not creatable on SQLite. **New talent/workforce models will use `JSON` columns** so they're SQLite-testable without Postgres.

### Alembic (`backend/alembic/`)
- `versions/001_initial_schema.py` — revision `001_initial_schema`, **down_revision = None**. Creates users/resumes/job_descriptions/analysis_results. **HEAD revision = `001_initial_schema`** → new migration chains `down_revision = "001_initial_schema"`.

### Tests (`backend/tests/`) — no conftest, no test DB, no TESTING flag
- `test_auth.py`: health check, register-missing→422, bad-login→401/500, `/auth/me` no token→401.
- `test_resume.py`: list/upload/get unauthorized→401.
- `test_agents.py`: ⚠️ references **outdated output keys** (`extracted_skills`, `skill_count`) that agents no longer emit → likely failing baseline.
- DB-touching tests need Postgres (ARRAY + lifespan create_all). New talent tests will be **pure functions / SQLite** to run without Postgres.

### Scripts
- `scripts/seed_data.py` — seeds 4 users (admin@smartresume.com/Admin123!, alice/bob/carol). Extend in Phase 9 to build ontology+graph+synthetic résumés+demo batch.

### Backend Docker
- `python:3.11-slim`; system deps gcc/libpq; spaCy installed via versioned wheel URL; non-root appuser; healthcheck curl /health.

---

## Frontend (`frontend/`)
- **Deps:** React 18.2, react-router-dom 6.22, axios 1.6, zustand 4.5, recharts 2.12, react-hook-form+zod, react-dropzone, lucide-react, clsx, react-hot-toast, @react-oauth/google. **No reactflow/d3-force/elkjs yet** (add in Phase 7). Vite 5, Tailwind 3.4.
- **Routing** (`App.jsx`, BrowserRouter): `/login`→Login · `/dashboard`→Dashboard (ProtectedRoute) · `/lab`→AILab · `/analysis/:id`→Analysis · `/admin`→AdminDashboard (AdminRoute) · `/`→dashboard · `*`→login. Guards: `ProtectedRoute` (isAuthenticated), `AdminRoute` (role==admin).
- **Pages:** `Login`, `Dashboard` (upload + score breakdown + skills gap), `AILab` (pipeline viz + career predictions + keyword heatmap, polls `/analysis/result/{id}`), `Analysis` (KPIs + radar + feedback), `AdminDashboard`.
- **Components:** `UI/ScoreCard`, `UI/SkillChip` (category colors), `UI/ActivityFeed`; `Charts/ScoreBreakdownChart`, `Charts/SkillsGapChart`, `Charts/AdminCharts`; `Layout/Sidebar`+`Topbar` (defined but NOT wired into routing — opportunity to add nav for new pages).
- **API** (`src/api/`): `client.js` axios `baseURL = VITE_API_URL || http://localhost:8000`, Bearer token from localStorage, 401→logout. Helpers in `auth.js/resume.js/analysis.js/admin.js`. (Add `talent.js`, `workforce.js`.)
- **Stores** (`src/store/`): `authStore` (user, accessToken, isAuthenticated), `analysisStore` (currentAnalysis, analyses, resumes, poll).
- **Theme** (`tailwind.config.js`): primary **teal** (`primary-500 #1D9E75`), dark slate palette, fonts Inter/Syne/DM Mono. Globals: `.glass-card`, `.gradient-text`. → maps to build.md node colors: present=teal(primary), adjacent=orange(amber), missing=slate(dark).
- **Vite proxy:** `/api/*` → `http://localhost:8000/*` (strips `/api`).
- **Branding** ("Smart Resume Analyzer" → "TalentGraph AI"): `package.json` name, `index.html` title+meta, `Login.jsx` logo (~L113-118), `Sidebar.jsx` logo (~L54-56)+comment.

---

## New code to add (by phase)
- `backend/app/talent/` — `ontology/` (skills.json, roles.json, embeddings .npy, graph), `adjacency.py`, `trajectory.py`, `explain.py`, `fairness.py`, `llm.py` (provider factory).
- `backend/app/agents/graph.py` — LangGraph `StateGraph` (Phase 5); `pipeline.py` becomes thin adapter.
- `backend/app/models/talent.py` + `workforce.py` — new JSON-based tables; Alembic migration `002_*` (down_revision `001_initial_schema`).
- `backend/app/routers/talent.py` + `workforce.py`.
- `backend/scripts/build_skill_graph.py`, `gen_sample_resumes.py`.
- `frontend/src/pages/TalentGraph.jsx`, `CareerTrajectory.jsx`, `WorkforceDashboard.jsx`; `components/WhyPanel.jsx`; `api/talent.js`, `api/workforce.js`.
