# TalentGraph AI

> **Explainable talent intelligence.** We read *adjacent skills* and forecast *career trajectories* to reveal potential that keyword matching misses — and we show the transparent **"why"** behind every score.

TalentGraph AI ingests a résumé (or many), extracts a skill profile, places those skills in an **embedding-based skill graph**, surfaces **adjacent skills** the person is well-positioned to learn, predicts **career trajectories** (current role → next roles with readiness and a rough horizon), and for *every* recommendation produces a transparent **decomposition** of the score plus a fairness check. A batch mode aggregates many résumés into a **Workforce Intelligence** view (skill coverage, gaps, internal-mobility candidates). The whole pipeline runs as an orchestrated **multi-agent graph (LangGraph)**.

> **Honesty first.** Every number the app shows is either (a) computed from a real, interpretable function, or (b) clearly labelled *illustrative / synthetic*. We do **not** present heuristics as if they were trained on proprietary career data. Provenance travels with every response. See [Data & Methodology](#data--methodology).

---

## What's inside

| Capability | What it does | How (honest) |
|---|---|---|
| **Adjacent Skill Intelligence** | Ranks skills you don't have but are positioned to learn | Real MiniLM cosine similarity over a skill graph; `learn_probability` is an explicit documented weighted sum |
| **Career Trajectory** | Current role → ranked next roles with readiness + horizon | Interpretable weighted skill-overlap vs role core skills; horizon is a labelled heuristic |
| **Explainability (every score)** | A `value`, the literal weighted `contributors`, `method`, a grounded `rationale`, `confidence`, and `data_provenance` | Scores are explicit weighted sums → contributors are the literal decomposition; the LLM only *phrases* the rationale (guarded) |
| **Fairness allowlist** | Scores depend ONLY on `skills` / `experience_years` / `role_history` | A governance control (not a trained debiaser); emits `bias_warnings` for any disallowed proxy |
| **Workforce Intelligence** | Many résumés → coverage, gaps, internal-mobility candidates with evidence | Aggregates the interpretable readiness model; demo set is synthetic |
| **Multi-agent orchestration** | LangGraph `StateGraph` over the engines | The original deterministic agents are kept as the tools each node calls |

---

## Architecture

### Current → Target

```mermaid
flowchart LR
  subgraph CUR["Before (2024 resume tool)"]
    R1["Resume PDF"] --> P1["Parse"] --> A1["ATS score"] --> S1["Suggestions"]
  end
  subgraph TGT["TalentGraph AI"]
    R2["Resume PDF"] --> P2["Parse + skill extract"]
    P2 --> G2["Skill graph + adjacency"]
    G2 --> C2["Career trajectory"]
    C2 --> X2["Explainability + fairness"]
    X2 --> L2["Learning path"]
    L2 --> D2["Talent / Workforce dashboard"]
  end
```

### Multi-agent graph (LangGraph)

```mermaid
flowchart TD
  START(["Resume text"]) --> A1["Resume Intelligence: skills, experience, education"]
  A1 --> A2["Skill Intelligence: embed skills, build graph, adjacent skills"]
  A2 --> A3["Career Trajectory: rank roles, transitions, horizon"]
  A2 --> A4["Transparency: per-score why-decomposition + bias check"]
  A3 --> A5["Learning: courses, projects, certs to close gaps"]
  A4 --> A5
  A5 --> AGG["Aggregator: assemble TalentProfile result"]
  AGG --> END(["Persist + return"])
```

The original five agents (parser, skill analyzer, ATS, career, feedback) are **kept as the tools** the nodes call — this was a refactor, not a rewrite. The old `/analysis/run` flow still works and now also returns adjacency + trajectory + explainability.

---

## Quick start

**Requirements:** Docker + Docker Compose. The only secret you must supply is a free **Gemini API key** (and even that is optional — the app runs with deterministic, grounded rationales without it).

```bash
# 1. Configure (only GEMINI_API_KEY is needed for live LLM rationale)
cp .env.example .env
#   edit .env → set GEMINI_API_KEY=... (free: https://aistudio.google.com)
#   leave it blank + TESTING=1 to run fully offline with grounded fallback rationales
#   to use a different provider: set LLM_PROVIDER=openai (+OPENAI_API_KEY, OPENAI_MODEL)
#                                 or LLM_PROVIDER=anthropic (+ANTHROPIC_API_KEY)

# 2. Build & run
docker compose up --build

# 3. Seed a working demo (graph + synthetic résumés + users + a workforce batch)
make seed

# 4. Open
#    Frontend: http://localhost:5173
#    API docs: http://localhost:8000/docs
#    Login: admin@talentgraph.ai / Admin123!
```

> **First build is large/slow:** the backend image installs `torch` (CPU) for local embeddings. The runtime API itself only needs `numpy`; the embedding model is used at build/seed time.

### Local (no Docker)

```bash
# Backend (Python 3.11 recommended)
cd backend && python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/build_skill_graph.py        # build embeddings + graph (also committed)
TESTING=1 uvicorn app.main:app --reload     # DB-backed routes need a Postgres
# Frontend
cd frontend && npm install && npm run dev
```

The stateless talent endpoints (`/talent/adjacency`, `/talent/trajectory`, `/talent/skill-graph`) need **no database**.

---

## Key endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/talent/adjacency` | Adjacent skills + explainability |
| POST | `/talent/trajectory` | Current role → ranked next roles |
| POST | `/talent/skill-graph` | Colour-coded nodes/edges for the graph view |
| GET  | `/talent/explain/{score_id}` | The full decomposition of any stored score |
| GET  | `/talent/fairness` | The scoring allowlist + governance statement |
| POST | `/workforce/demo` | Aggregate over the built-in synthetic set (no upload) |
| POST | `/workforce/batch` | Upload N résumé PDFs → org aggregate |
| GET  | `/workforce/batch/{id}` | Fetch a stored aggregate |

Every score carries the explainability contract:

```json
{
  "value": 0.72,
  "label": "Senior Backend Engineer readiness",
  "contributors": [
    {"factor": "Python", "direction": "positive", "weight": 0.14, "evidence": "present in profile"},
    {"factor": "Apache Kafka", "direction": "negative", "weight": -0.14, "evidence": "not found in profile"}
  ],
  "method": "interpretable weighted skill-overlap … | horizon: HEURISTIC bucket",
  "rationale": "Senior Backend Engineer readiness scores 72%; driven by Python, FastAPI, PostgreSQL; held back by missing Apache Kafka.",
  "confidence": "medium",
  "data_provenance": "LLM-curated illustrative role ontology … + MiniLM embeddings"
}
```

---

## Data & Methodology

**Real / computed:**
- **Embeddings** — `all-MiniLM-L6-v2` (sentence-transformers), local CPU. Real vectors, real cosine similarities.
- **Skill graph** — literal top-k of those cosine similarities (k=8, threshold 0.35): ~2,800 edges over 712 skills.
- **`learn_probability`** — explicit weighted sum: `0.60·mean_cosine_to_held + 0.25·support_factor + 0.15·prerequisite_factor`.
- **Role readiness** — interpretable weighted overlap vs a role's core skills (held = full credit, missing-but-adjacent = 0.4×, missing = gap). Readiness == the sum of positive contributions.
- **Explainability** — contributors are the *literal* decomposition of the score, not guessed. The LLM only phrases the one-sentence rationale, and a guard rejects any rationale that names a skill outside the contributors.

**Illustrative / synthetic (labelled as such):**
- **Skill & role ontology** — 712 skills / 82 roles, *LLM-curated, illustrative* (structure inspired by public ESCO/O*NET taxonomies; not trained on or copied from proprietary data).
- **Career adjacencies & the time horizon** — typical industry transitions / a documented bucketed heuristic, not a statistical forecast.
- **Workforce demo résumés** — 20 synthetic personas, no real personal data.

This honesty *is* the product: explainability and honest provenance are exactly the "Responsible AI" pitch.

---

## Tech stack

FastAPI (async) · SQLAlchemy 2 / Postgres · LangGraph · sentence-transformers (MiniLM) · Gemini / OpenAI / Anthropic for rationale phrasing (single config switch) · React 18 + Vite + Tailwind + Zustand + Recharts + React Flow.

## Project docs
[`build.md`](build.md) · [`DECISIONS.md`](DECISIONS.md) · [`BUILD_LOG.md`](BUILD_LOG.md) · [`CODEBASE_MAP.md`](CODEBASE_MAP.md) · [`DEPLOY.md`](DEPLOY.md) · [`INTERVIEW_KIT.md`](INTERVIEW_KIT.md)

## License
See repository. The ontology and synthetic résumés are illustrative demo data.
