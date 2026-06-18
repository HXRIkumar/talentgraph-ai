# DECISIONS.md — TalentGraph AI

Every default the overnight agent chose, one line each. Sorted by phase.
Format: `[PHASE] decision — rationale`.

## Phase 0 — Ingest & baseline
- [0] Flattened the cloned `smart-resume-analyzer/` subdir up to the repo root — so build.md's paths (`backend/`, `frontend/`, root `Makefile`/`docker-compose.yml`) resolve as written. Git tracks the moves as renames.
- [0] Preserved the original fancy GitHub landing README as `README_LEGACY.md` — nothing lost; the real project README (now at root) gets rewritten in Phase 9.
- [0] Docker daemon is DOWN in this build environment → used the build.md-sanctioned fallback: verify locally via `uvicorn`/`pytest` + a python3.11 venv. The `docker-compose*.yml` files are kept correct and unmodified so `docker compose up --build` works on the human's machine.
- [0] Backend venv uses **Python 3.11.13** (`/opt/homebrew/bin/python3.11`), not the system Python 3.14 — torch/spacy/sentence-transformers have no 3.14 wheels yet.
- [0] Created local `.env` (gitignored) with placeholder secrets, `GEMINI_API_KEY` blank, `TESTING=1`, `LLM_PROVIDER=gemini` — app + tests run with zero real secrets; human supplies only `GEMINI_API_KEY` for live LLM rationale.
