# BUILD_LOG.md — TalentGraph AI overnight build

Append-only progress journal. One entry per phase + notable events.
All timestamps are the human's local date (build ran 2026-06-19, overnight).

---

## 2026-06-19 — Phase 0: Ingest & baseline ✅

**Done**
- Cloned `Smart-Resume-Analyzer-AI-Powered-Multi-Agent-Platform`; flattened the nested `smart-resume-analyzer/` package to the repo root (git history preserved; moves recorded as renames). Kept the original GitHub landing README as `README_LEGACY.md`.
- Probed environment: **Docker daemon unavailable** → fell back to local `uvicorn`/`pytest` verification (build.md §Phase 0 sanctions this). System Python is 3.14 (no ML wheels); created a **python3.11** venv at `backend/.venv`.
- Created local `.env` (gitignored): placeholders only, `GEMINI_API_KEY` blank, `TESTING=1`, `LLM_PROVIDER=gemini`.
- Installed base `backend/requirements.txt` into the venv cleanly (fastapi, sqlalchemy, spacy, sklearn, google-generativeai, pdfplumber, pytest…).
- Wrote `CODEBASE_MAP.md` (backend + frontend fully mapped via two parallel Explore agents).

**Baseline test result (recorded, NOT fixed per build.md):** `pytest` → **0 passed / 13 failed**. Two pre-existing root causes, both unrelated to my work:
  1. `test_agents.py` (6) — tests use an outdated agent API (`AgentResult` treated as a dict / old output keys like `extracted_skills`).
  2. `test_auth.py`+`test_resume.py` (7) — rely on a `client` httpx `AsyncClient` fixture that **no conftest provides** (fixture is a bare async-generator). Also DB tests need Postgres (unavailable; Docker down).
  → New `talent/` tests will be written as **pure functions / SQLite** so they pass without Postgres. The broken httpx fixture + outdated agent tests are slated for Phase 9 ("full test pass").

**App boot:** Full `docker compose up --build` not runnable here (Docker daemon down) — compose files left intact & correct for the human's machine. Local boot verified at endpoint level in later phases via TestClient.

**Parked / notes**
- Docker fallback (not a blocker). See `answer-this.md` if anything needs the human.
