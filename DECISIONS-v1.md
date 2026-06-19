# DECISIONS.md — TalentGraph AI

Every default the overnight agent chose, one line each. Sorted by phase.
Format: `[PHASE] decision — rationale`.

## Phase 0 — Ingest & baseline
- [0] Flattened the cloned `smart-resume-analyzer/` subdir up to the repo root — so build.md's paths (`backend/`, `frontend/`, root `Makefile`/`docker-compose.yml`) resolve as written. Git tracks the moves as renames.
- [0] Preserved the original fancy GitHub landing README as `README_LEGACY.md` — nothing lost; the real project README (now at root) gets rewritten in Phase 9.
- [0] Docker daemon is DOWN in this build environment → used the build.md-sanctioned fallback: verify locally via `uvicorn`/`pytest` + a python3.11 venv. The `docker-compose*.yml` files are kept correct and unmodified so `docker compose up --build` works on the human's machine.
- [0] Backend venv uses **Python 3.11.13** (`/opt/homebrew/bin/python3.11`), not the system Python 3.14 — torch/spacy/sentence-transformers have no 3.14 wheels yet.
- [0] Created local `.env` (gitignored) with placeholder secrets, `GEMINI_API_KEY` blank, `TESTING=1`, `LLM_PROVIDER=gemini` — app + tests run with zero real secrets; human supplies only `GEMINI_API_KEY` for live LLM rationale.

## Phase 1 — Ontology, embeddings, skill graph
- [1] Ontology provenance is **"LLM-curated, illustrative"** (not scraped ESCO/O*NET). Scraping public taxonomies reliably overnight was too risky/slow; build.md explicitly sanctions the labelled-illustrative fallback. Honesty preserved via `provenance` fields surfaced in every API response.
- [1] Ontology size: **712 skills / 82 roles** (build.md asked 600-1000 / 40-80). Authored by a subagent against a strict schema; self-validated (no dup names, every role `core_skill` cross-references a real skill name, all anchor skills present).
- [1] Embeddings: `all-MiniLM-L6-v2` (free, local CPU), normalized; cosine similarity. Skill graph = top-k=8 neighbours per skill above cosine 0.35 → 2819 edges, avg degree 8.0. Real numbers, no black box.
- [1] **Committed the generated artifacts** (`skills_embeddings.npy` ~1MB, `skill_graph.json`, `skills_index.json`) so a clean clone + the test suite work WITHOUT torch installed. `make graph` / `make seed` regenerate them. Tradeoff: ~1MB binary in git vs. requiring heavy ML deps to run tests.
- [1] Runtime resolves résumé skills to ontology names via exact/alias/case-insensitive match (no model needed at request time); embedding-based fuzzy match is an optional, lazy fallback only.
- [1] Pinned `sentence-transformers==3.4.1`, `numpy==1.26.4` (resolved torch 2.12.1). Noted: first Docker build is large/slow due to torch; runtime API needs only numpy.

## Phase 2 — Adjacent Skill Intelligence
- [2] Introduced the explainability contract module (`explain.py`) in Phase 2, not Phase 4 — Phase 2 scores must already carry it. Phase 4 extends it (LLM rationale, fairness, `/explain` endpoint).
- [2] `learn_probability` formula = `0.60*mean_cosine_to_held + 0.25*support_factor + 0.15*prereq_factor` (support saturates at 4, prereq at 3, prereq threshold cosine 0.50). Explicit + documented in `method`, not a mystery number.
- [2] Adjacency/trajectory/skill-graph endpoints are **stateless over the posted skill list** (no DB) → testable via sync TestClient with an auth override; no Postgres needed. `conftest.py` avoids the DB-touching lifespan by not using TestClient as a context manager.
- [2] Added a `POST /talent/skill-graph` endpoint (color-coded present/adjacent/missing nodes + edges) to feed the Phase 7 React Flow view directly.

## Phase 4 — Explainability + fairness
- [4] LLM rationale is OPT-IN, not on every score: `decompose()` defaults to the grounded deterministic rationale (free, no N× LLM calls per request). `rationale_llm()` (Gemini/Anthropic/mock) is available + guarded for where phrasing matters. Honesty contract holds either way (both grounded).
- [4] Hallucination guard = word-boundary scan: reject a rationale if it names any known ontology skill NOT in the score's contributors; regenerate once, else fall back. Conservative but blocks the "invented skill" failure.
- [4] New tables use **String(36) UUIDs + JSON** (not pg.UUID/ARRAY) so they create on both Postgres and the SQLite test DB. Logical FKs (resume_id/owner_id) are NOT hard DB FKs → tables are independently creatable for tests; integrity enforced in the service layer.
- [4] Collapsed §3.4's separate ROLE_READINESS + ADJACENT_SKILLS into one **`talent_scores`** ledger (kind discriminator) — simpler, and exactly what `/explain/{score_id}` needs. SKILLS/SKILL_EDGES tables added for §3.4 fidelity but runtime engines read the JSON graph (faster, read-only); seed can populate them (Phase 9).
- [4] Added `aiosqlite==0.20.0` to requirements as the test DB driver; DB tests use a temp-file SQLite with `NullPool` to avoid asyncio cross-loop connection issues.

## Phase 5 — LangGraph refactor
- [5] LangGraph node named `learning_path` (not `learning`) — LangGraph 0.3 forbids a node name that collides with a state key (`learning`).
- [5] New talent intelligence rides inside the existing `career_predictions` JSON column under key `talent_intelligence` → no AnalysisResult schema change, surfaces through the existing AnalysisResponse.
- [5] Kept the legacy `CareerPredictionAgent` running alongside the new trajectory engine (preserves the old `predictions` list the current UI reads) — additive, not destructive.

## Phase 6 — Workforce Intelligence
- [6] Internal-mobility thresholds: readiness ≥ 0.60 = mobility candidate, ≥ 0.70 (top next role) = promotion-ready. Documented, illustrative.
- [6] Default target roles (when none supplied) = the 6 most common "best next role" across the population — surfaces realistic internal mobility targets automatically.
- [6] Demo path (`POST /workforce/demo`) uses committed synthetic personas directly (no PDF parsing) so the dashboard demos instantly on a clean clone; `POST /workforce/batch` is the real multipart-PDF path. Synthetic résumé PDFs are generated by a script and git-ignored (`backend/sample_resumes/`).
- [6] Added `fpdf2==2.7.9` for synthetic PDF generation; core PDF fonts are latin-1 so synthetic text is sanitised to latin-1.

## Phase 7 — Frontend rebrand + skill graph
- [7] Graph layout: used a **deterministic concentric layout** (present in the centre ring, adjacent around it) instead of `d3-force`/`elkjs`. Reason: zero extra deps, deterministic (no async simulation flakiness in an unattended build), and clearer for a small status-grouped graph. build.md offered either; logging the deviation.
- [7] `reactflow@11.11.4` (React 18 compatible, classic package name as build.md specified — not the v12 `@xyflow/react`).
- [7] Wired the previously-unused `Sidebar` into a new `Layout` shell so all authenticated pages share nav — the original app had no navigation between pages.
- [7] Talent views default to the latest analysis's `present_skills`, falling back to a demo skill set + a manual editor so the views are usable before any résumé upload.
- [7] Node colors map to the build.md spec via the existing palette: present=teal(primary), adjacent=orange(amber), missing=slate.

## Post-build — OpenAI provider
- [+] Added `openai` as a first-class branch in the existing `get_llm()` factory (not a rewrite): `chat.completions.create`, **temperature 0.2**, key/model from `OPENAI_API_KEY`/`OPENAI_MODEL` (default `gpt-4o-mini`), lazy SDK import. Pinned `openai==1.109.1`.
- [+] Routed the **FeedbackAgent through the same factory** — removed its direct `google.generativeai` call so no provider is bypassed; mock (TESTING/no key) → rule-based fallback preserved.
- [+] Hallucination guard unchanged and confirmed live: a real `gpt-4o-mini` rationale passed `rationale_is_grounded`.
- [+] Note: local non-Docker runs must start from the **repo root** for `config.py`'s `env_file=".env"` to find the root `.env` (Docker loads it via compose `env_file`).

## Post-build — frontend lint / runtime-crash fix
- [+] Fixed a blank-page runtime crash: `Sidebar.jsx` rendered `<FileText/>` but the rebrand edit had dropped `FileText` from its lucide-react import. Vite build doesn't catch undefined references (they only throw at runtime), so the build passing was misleading.
- [+] Added `frontend/.eslintrc.cjs` (the repo had NO eslint config, so `npm run lint` was a no-op). It enables `no-undef` (undefined variables) + `react/jsx-no-undef` (undefined JSX components, e.g. an unimported icon) — proven to catch both via a probe. Full `src` sweep after the fix: **0 undefined-identifier errors**. `allowEmptyCatch` set so the intentional best-effort localStorage catches don't error.

## Post-build — Redis host-port remap
- [+] `docker-compose.yml` redis host port remapped **`6379:6379` → `6381:6379`** (host 6381 → container 6379). Host 6379 and 6380 are taken by other projects (`ppos-redis`, `pms-talbotiq-redis-1`). Container-internal port stays 6379. **In-container `REDIS_URL` is unchanged** — backend reaches Redis via the service name on the internal port (`redis://redis:6379/0`, compose `environment:`). Updated only the host-facing default in `config.py` (`redis://localhost:6379` → `localhost:6381`) for local non-Docker runs. No other services/projects touched.

## Post-build — Postgres host-port remap
- [+] `docker-compose.yml` postgres host port remapped **`5432:5432` → `5434:5432`** (host 5434 → container 5432). Host 5432 and 5433 are already taken by other projects on this Mac (`ppos-postgres`, `xeno-loop-pg`). Container-internal port stays 5432. **In-container `DATABASE_URL` is unchanged** — the backend reaches Postgres via the service name on the internal port (`postgresql+asyncpg://…@postgres:5432/…`, set in the compose `environment:` block); the host remap only affects host-side access (e.g. a GUI client / alembic-from-host). Updated the host-facing default in `config.py` to `localhost:5434` for local non-Docker runs. No other containers/projects touched (`docker-compose.prod.yml` does not publish the DB to the host).

## Post-build — Docker CPU torch
- [+] `backend/Dockerfile` installs **CPU-only `torch==2.3.1`** from `https://download.pytorch.org/whl/cpu` BEFORE `pip install -r requirements.txt`, so the transitive torch dep (via sentence-transformers) is pre-satisfied and pip never pulls the default CUDA build / `nvidia-*` wheels. torch is intentionally NOT pinned in requirements.txt (left transitive). Verified in a scratch venv: torch 2.3.1 from the CPU index → `pip list | grep -i nvidia` empty (before AND after installing sentence-transformers 3.4.1 + transformers 4.57.6); `SentenceTransformer("all-MiniLM-L6-v2")` loads and encodes (384-dim) under torch 2.3.1 — compatible, no fallback needed.

## Post-build — dependency fix
- [+] Bumped `pydantic` 2.6.1 → **2.9.2** and `pydantic-settings` 2.2.1 → **2.4.0** to resolve a Docker build failure: `langchain-core==0.3.86` requires `pydantic>=2.7.4`, which the old `pydantic==2.6.1` pin violated. No `pydantic-core` pin exists — pydantic 2.9.2 pulls its matching `pydantic-core==2.23.4` automatically. Pins kept exact (not loosened). Verified via a **fresh-venv clean `pip install -r requirements.txt`** (exit 0, `pip check` clean) and the full backend suite (**49 passed**) — no validation/serialization regressions. Resolved: pydantic 2.9.2 · pydantic-core 2.23.4 · pydantic-settings 2.4.0 · fastapi 0.110.0 · spacy 3.7.1 · langchain-core 0.3.86.
