# PROJECT_AUDIT.md — TalentGraph AI

*Read-only audit, 2026-08-28. HEAD `0cb937f` (2026-07-05). Tree clean, 7 commits unpushed, only branch `main`.*

## 1. IDENTITY

**TalentGraph AI** (`github.com/HXRIkumar/talentgraph-ai`). Upload a résumé PDF; a LangGraph pipeline of deterministic agents extracts skills grounded in the résumé's literal text, scores it on an ATS rubric, places the skills in a precomputed MiniLM cosine graph (712 skills / 82 roles), and returns adjacent skills to learn, ranked next roles with readiness, and a per-score decomposition naming the literal weighted contributors. An LLM only *phrases* rationales and is guarded against introducing factors. Batch mode aggregates résumés into workforce coverage/gap/mobility views; an operator console shows LLM config, cost estimate, per-agent timings.

Users: a job-seeker, and one operator/analyst. Problem: résumé-AI that hallucinates skills and scores. The project's real subject is *refusal to fabricate* — mostly delivered, with the exceptions in §4. ~8.8k Python LOC, ~3.4k JSX. A working system, not a shell.

## 2. STACK & ARCHITECTURE

- **Backend:** Python 3.11, FastAPI 0.110, SQLAlchemy 2.0 async + asyncpg, Alembic, pydantic-settings, pdfplumber, spaCy `en_core_web_sm`, numpy. LangGraph `StateGraph` (`backend/app/agents/graph.py`) over 5 legacy agents.
- **Embeddings:** sentence-transformers used *offline* (`scripts/build_skill_graph.py`) to emit `skill_graph.json` + `.npy`; runtime reads JSON and needs only numpy (`app/talent/store.py`).
- **Data:** PostgreSQL 15, 9 tables. Redis 7 is provisioned in both compose files and **never imported by app code** — dead infra.
- **LLM:** factory in `app/talent/llm.py` — gemini / anthropic / openai / offline `_MockLLM`; `TESTING=1` forces mock.
- **Frontend:** React 18 + Vite, Tailwind, Zustand, axios, React Flow, Recharts, framer-motion. 8 routes, client-side-only auth guard.
- **Flow:** browser → axios (`VITE_API_URL`, default `http://localhost:8000`) → FastAPI → Postgres. Uploads go to local disk, not object storage. Prod compose serves the built SPA via nginx with an unused `/api/` proxy.

## 3. WHAT ACTUALLY WORKS

- Content-sufficiency / grounding gate, `app/talent/grounding.py` — **[WORKS]**, 8 tests; blank or non-résumé → 0 skills, 0 scores.
- Adjacent-skill intelligence, documented `learn_probability` weights, per-candidate contributors — **[WORKS]** (`talent/adjacency.py`).
- Career trajectory readiness + labelled horizon heuristic — **[WORKS]** (`talent/trajectory.py`).
- Explainability contract + LLM hallucination guard `rationale_is_grounded` — **[WORKS]**.
- LangGraph orchestration with real per-agent `execution_ms` audit log — **[WORKS]**.
- Auth register/login/JWT/bcrypt/admin gate — **[WORKS]**. Google OAuth — **[PARTIAL]**, no client ID configured.
- Upload → analysis → persisted result → `/analysis/result/{id}` — **[WORKS]**.
- Operator console `/admin/operator-metrics` — **[PARTIAL]**: pipeline health real; cost a hardcoded $0.0002/call estimate; `conversion_rate` literal `30.0` (`admin_service.py:79`).
- Workforce Intelligence — **[MOCKED DATA]** by default (synthetic `ontology/sample_profiles.json`, honestly labelled in UI).
- Talent Graph / Career Trajectory — **[WORKS]**, falling back to `DEMO_SKILLS` (`hooks/useLatestSkills.js`) with an honest "demo skills" badge.
- Job-description gap analysis, `routers/job.py` (3 endpoints) — **[dead — no caller]**; no frontend client, `job_id` never supplied.
- Score Radar on `/analysis/:id` — **[MOCKED DATA]**, see §4.3.

## 4. WHAT IS BROKEN OR MISSING

1. **Prod frontend is dead on arrival.** `docker-compose.prod.yml:81-85` builds with no `VITE_API_URL` build arg and `frontend/Dockerfile` declares no `ARG`, so `api/client.js:4` bakes `http://localhost:8000` into the bundle — every API call from a real host fails. The nginx `/api/` proxy is never used, and CSP `connect-src 'self' http://backend:8000` would block it anyway.
2. **Prod schema never migrates.** `create_all` was removed from `main.py`; dev compose runs `alembic upgrade head` but **prod compose has no migration step** → fresh prod DB has zero tables, every request 500s.
3. **The Score Radar is fabricated.** `pages/Analysis.jsx:86-92` — axes are arithmetic on two scores (`resume_score + 5`, `ats_score - 5`, `resume_score - 10`) with hardcoded fallbacks `50/45/40/55/60`. Real ATS `component_scores` are in the payload and used correctly on the Dashboard, not here. Contradicts README, `RELEASE_NOTES.md`, and `BUILD_LOG.md:270`.
4. **Confidence unit bug.** Backend returns 0.0–1.0 (`career_prediction_agent.py:178`); `AILab.jsx:309-325` renders `width: ${confidence}%` and `Math.round(confidence)%`, so 0.62 shows as a 1% bar. `STATE_OF_TRUTH.md` mis-diagnosed this as "a real (low) score".
5. **Five DB columns permanently zero.** `analysis_service.py:102-127` has two no-op loops (`for … break`, empty body) then persists `objectives_score…experience_score = 0`. Nothing reads them.
6. **AILab's live pipeline is still a fake animation** — `setInterval(800ms)` over 5 labels (`AILab.jsx:50-62`); real timings appear only after completion, while the page says "in real-time".
7. **Two SECRET_KEY sources.** `utils/security.py:12` uses `os.getenv("SECRET_KEY", "fallback-secret-key-change-in-production")`, bypassing pydantic settings — any run loading `.env` via pydantic but not into the process env signs JWTs with a public fallback.
8. **Refresh tokens authenticate everything.** `dependencies.py:22-27` never checks `payload["type"]`, so a 7-day refresh token works as an access token.
9. **No rate limiting.** `routers/auth.py:6,53` are notes saying to add slowapi. Login is unthrottled.
10. **No React error boundary** (`main.jsx`) — any render throw is a blank page; that exact failure already happened (commit `37f480d`).
11. Upload validation is extension-only (`utils/file_utils.py:validate_pdf`) — no magic-byte/MIME check.
12. `/analysis/run` returns **202** and documents "runs as a background task", but runs inline; the injected `background_tasks` is unused. Axios timeout 30s.
13. CI's frontend test step is `npx vitest run --passWithNoTests … || echo "No test files found"` — vitest isn't a dependency. **Zero frontend tests.**
14. Local `DATABASE_URL` default is `smart_resume_db` (`config.py:24`, `.env.example`) but compose creates `smart_resume` → host-side alembic fails.
15. Rename leftovers: `sra-*` container names, DB `smart_resume`, and `README_LEGACY.md`, `PROMPT-v1.md`, `build-v1.md`, `DECISIONS-v1.md`, `answer-this-v1.md` at repo root.

## 5. COMPLETION ESTIMATE

- **Data model — 92%.** 9 tables; I verified models and migrations match column-for-column, zero drift. 5 columns dead.
- **Backend / API — 85%.** 30 endpoints all reachable; 3 unused, two figures stubbed.
- **Core logic — 90%.** The talent engines are the strongest part and genuinely interpretable.
- **Frontend — 72%.** All 8 routes render real data, but two panels show fabricated/mis-scaled numbers; no error boundary.
- **Auth — 68%.** JWT+bcrypt+RBAC work; refresh-token confusion, fallback secret, no throttling, no password reset.
- **Error handling — 70%.** Strong server-side (request-ID, 3 global handlers, honest insufficient states); thin on the client.
- **Tests — 45%.** I ran them: **57 passed in 0.81s**. All stateless/SQLite — nothing covers successful login, `/analysis/run`, upload happy path, or admin analytics. 0 frontend tests.
- **Deployment — 35%.** Dev compose works; prod compose has two fatal defects (§4.1, §4.2) and has never been run.

## 6. PATH TO DEPLOYABLE

**MUST-HAVE-FOR-V1** (≈21h)
1. `ARG/ENV VITE_API_URL`, point SPA at `/api/`, fix CSP — `frontend/Dockerfile`, `docker-compose.prod.yml`, `api/client.js`, `nginx.conf` — **2h**
2. Add `alembic upgrade head` to prod backend command — `docker-compose.prod.yml` — **0.5h**
3. Radar from real `component_scores` — `pages/Analysis.jsx` — **1.5h**
4. Fix confidence ×100 — `pages/AILab.jsx` — **0.5h**
5. Single SECRET_KEY source; fail fast on default in production — `utils/security.py`, `config.py` — **1.5h**
6. Reject `type == "refresh"` — `dependencies.py` — **0.5h**
7. Delete the no-op loops; populate or drop the 5 columns — `analysis_service.py`, new `alembic/versions/003_*` — **2h**
8. React error boundary + route fallback — `main.jsx`, new component — **1.5h**
9. Rate limit `/auth/login`, `/resume/upload` (slowapi + Redis — finally uses Redis) — `main.py`, `routers/auth.py` — **2.5h**
10. Integration tests for the untested happy paths against real Postgres in CI — `tests/`, `.github/workflows/ci.yml` — **5h**
11. Magic-byte PDF validation, explicit 413/415 — `utils/file_utils.py`, `services/resume_service.py` — **1.5h**
12. Honest in-flight pipeline indicator — `pages/AILab.jsx` — **1h**
13. Fix DB-name mismatch; delete `*-v1.md`/`README_LEGACY.md`; rename `sra-*` — **1.5h**

**NICE-TO-HAVE:** frontend tests via Vitest+Playwright, reusing `backend/scripts/qa_*.py` (6h); job-description UI to unlock the 3 dead endpoints (5h); S3/R2 uploads for stateless containers (4h); enforced LLM spend cap (3h); `execution_ms` on the new talent nodes, currently "—" (2h); drop torch/sentence-transformers from the runtime image (3h).

## 7. AUTONOMOUS WORK PLAN

**(a) SAFE UNATTENDED:** items 3, 4, 6, 8, 12, 13, 18; item 7 *only* as a new additive migration (never edit 001/002); item 10's test-writing against SQLite; and the *config edits* for items 1–2 (writing them is safe, deploying is not). All run with `TESTING=1`, mock LLM, no network, no paid calls, no data loss. Verify with `cd backend && .venv/bin/python -m pytest -q` (baseline 57 passed) and `cd frontend && npm run build`.

**(b) NEEDS HUMAN INPUT**
- **Secret policy (5):** should a production start hard-fail on a default SECRET_KEY, and what is the real key?
- **Rate limits (9):** which limits, and may `slowapi`+`redis` be added to `requirements.txt`?
- **Dead columns (7):** drop `objectives_score…experience_score` or backfill from JSON? Dropping is destructive.
- **Deploy target:** Fly / Render / VPS? The prod URL sets `VITE_API_URL` and CORS `FRONTEND_URL`.
- **Live LLM:** run `TESTING=0` with a real key, and which provider? `.env` holds an OpenAI key with `LLM_PROVIDER=openai` but `TESTING=1`, so nothing calls it.
- **`git push`:** 7 unpushed commits; outward-facing, and CI has never run on them.
- **PII:** real résumés sit in `uploads/` (`JECIN (1).pdf`, several `hari-k-resume.pdf`). Delete before any deploy or demo?
- **Job-description UX (15):** where JD entry lives is a design decision.

## 8. BLOCKERS FOR OVERNIGHT RUN

**Present and sufficient:**
- `backend/.venv` (Python 3.11.13) with pytest/fastapi/sqlalchemy/langgraph — **verified: 57 tests pass in 0.81s**.
- `.env` with `TESTING=1` → all LLM calls mocked, **zero paid API usage**.
- Committed ontology: `skills.json`, `skill_graph.json` (721KB), `skills_index.json`, `roles.json`, `sample_profiles.json` — all the runtime needs.
- 20 synthetic résumé PDFs (`backend/sample_resumes/`, gitignored but on disk) + `tests/qa_fixtures.py`.
- Harnesses `scripts/qa_e2e.py`, `qa_browser.py`, `qa_grounding_browser.py`, `qa_ailab.py`, `qa_audit.py`.

**Absent or unusable:**
- `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` — all **empty** (Google login fails; email login works).
- `OPENAI_API_KEY` — **a real-looking `sk-` key is in `.env`** (gitignored, inert while `TESTING=1`). **Do not flip `TESTING=0` unattended.**
- `SECRET_KEY` — placeholder only; unusable for production.
- **Postgres is not known to be running.** UNKNOWN — needs inspection of whether Docker Desktop is up; last verified-running state was 2026-06-28 per `STATE_OF_TRUTH.md`. Every DB-backed route needs `docker compose up postgres` first.
- `skills_embeddings.npy` is gitignored (present locally, absent on clean clone). Harmless — no runtime path reads it; `use_embedding_fallback` defaults to `False`.
- spaCy `en_core_web_sm` — installed in the Docker image. UNKNOWN — needs inspection of whether it is in `backend/.venv`; if absent, résumé-parsing outside Docker may fail.
- Playwright browsers for the `qa_*_browser.py` harnesses — not verified installed.
- `frontend/node_modules` presence not verified; `npm run build` may need network.

## 9. RISKS

- **Flipping `TESTING=0`** starts billing the real OpenAI key in `.env` on every analysis — the costliest accident available here.
- **Docker rebuilds are expensive.** `backend/Dockerfile` installs `torch==2.3.1` CPU (~200MB), sentence-transformers, spaCy, and a model from a GitHub URL. Cold build is many minutes and network-dependent; avoid `--build` unattended.
- **Editing migrations 001/002 in place** corrupts existing DBs; compose runs `alembic upgrade head` on every backend start. New revisions only.
- `make clean` runs `docker compose down -v` — **destroys the Postgres volume**. Never invoke it.
- **Real PII on disk** in `uploads/` — identifiable people's résumés. Never commit, publish, or bake into an image.
- CI has never run against the 7 unpushed commits; a push could turn a public repo red.
- Prod compose caps the backend at 512MB with spaCy loaded — plausible OOM, untested.
- The dev frontend container runs `npm install` on every start — non-deterministic vs the lockfile.
- **Docs contradict code:** `BUILD_LOG.md:270` and `RELEASE_NOTES.md` claim the radar uses real component scores. Trust the code.

## 10. STANDOUT POTENTIAL

What a senior engineer would respect: the honesty architecture is real engineering, not a feature list. `grounding.py` classifies content sufficiency *before* scoring; `clean_skills` kills the exact false-positive class (`C`, `R`, `Go`, a bare `Apache`) that makes résumé parsers embarrassing; `llm.py::rationale_is_grounded` regex-checks the model's own sentence against the ontology and regenerates or falls back if the LLM smuggled in a non-contributor skill. That is an LLM used as a *renderer* over a deterministic scorer, with an enforcement gate — the correct architecture, and one most candidates build backwards. `adjacency.py` publishes its weights (`W_SIM=0.60`, `W_SUPPORT=0.25`, `W_PREREQ=0.15`) as module constants so every number is traceable. Precomputing embeddings offline so the API needs only numpy is a genuinely thoughtful operational call. Models match migrations exactly, and the git log reads like an engineer fixing real bugs, not a generator emitting features.

What makes it look generic: a dark-glassmorphism Tailwind dashboard with an "AI Lab" whose pipeline animation is a `setInterval`, a "Score Radar" whose axes are `resume_score ± 5`, and a Redis container nothing connects to. The gap between the rigorous backend and the two lying frontend panels is the worst signal in the repo, because it undercuts the one claim the project is built on — and the docs assert the opposite of what the code does. 57 tests finishing in 0.81s without touching Postgres, plus a CI step that only echoes "No test files found", read as coverage theater. The `-v1.md` files and `sra-*` names show the seams of a rename.

**Single highest-credibility addition:** a CI job that runs the adversarial grounding harness against the real stack (Postgres + a live browser) and **fails the build** when any UI surface renders a number without provenance — then delete the radar's arithmetic and the fake animation as the first two things it catches. That turns "we claim we don't fabricate" into an enforced invariant, which is the one change that would make an interviewer stop skimming.
