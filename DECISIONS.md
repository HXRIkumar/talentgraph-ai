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
