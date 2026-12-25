<div align="center">

# TalentGraph AI

**Hiring AI that can show its reasons.**<br>
It reads a résumé, finds the skills that are really there, and explains every score it gives.

[![CI](https://github.com/HXRIkumar/talentgraph-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/HXRIkumar/talentgraph-ai/actions/workflows/ci.yml)
![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/frontend-React-149ECA?logo=react&logoColor=white)
![LangGraph](https://img.shields.io/badge/agents-LangGraph-1C3C3C)

[What it does](#what-it-does) · [Why you can trust the scores](#why-you-can-trust-the-scores) · [How it works](#how-it-works) · [Run it](#quick-start) · [Case study](https://hxri.dev/work/talentgraph-ai)

</div>

![The skill graph: the skills a person has, the skills they could learn next, and the reasons behind one score](docs/images/skill-graph.webp)

Click any score and you see what it is made of: which skills pushed it up, which ones are missing, how it was
calculated and how sure the system is. A recruiter can answer "why this person?" without guessing.

## What it does

| | |
| --- | --- |
| **Reads a résumé** | Finds the skills, and keeps only the ones that are written in the résumé. |
| **Shows what is close** | Maps 712 skills and points to the ones a person could learn next, with the reason. |
| **Suggests next roles** | Compares the person with 82 roles and shows how ready they are for each one, and what is missing. |
| **Looks at a whole team** | Takes many résumés and shows the team's strengths, its gaps and who could move into which role. |

| Next roles, with what is missing | A whole team at once |
| --- | --- |
| ![Career trajectory](docs/images/career-trajectory.webp) | ![Workforce intelligence](docs/images/workforce-intelligence.webp) |

The people in the team view are made up. The skill and role data is illustrative, and the app says so.

---

## Why you can trust the scores

A hiring tool must never invent a skill, so TalentGraph AI checks before it speaks:

- A blank, unreadable, or non-résumé file returns a clear **`insufficient_content`** result — **zero skills, zero scores, no trajectory** — with a plain-language reason, instead of inventing data.
- Every extracted skill must be **provably present in the résumé text**; ambiguous single-token matches (`C`, `R`, `Go`) are dropped unless corroborated.
- Every number shown is either computed by a documented, interpretable function, or **clearly labelled illustrative / synthetic**. Provenance travels with every response.

This is verified by an **adversarial QA harness** (`blank` / `not_a_resume` / `keyword_stuffed` / `stuffed_resume` / `sparse_resume` / `strong_resume`) that runs the real pipeline end-to-end — see [`backend/tests/test_grounding.py`](backend/tests/test_grounding.py).

| Upload | What it returns |
|---|---|
| blank PDF | `insufficient_content` · 0 skills · 0 scores |
| a recipe (non-résumé) | `insufficient_content` · 0 skills (no `C`/`Go`/`R` false positives) |
| pure keyword stuffing | `insufficient_content` · 0 skills · 0 scores — a wall of technology names is not a person |
| a real résumé repeating one skill 40× | the skill **once**, and no higher a score than the same résumé saying it once |
| a sparse résumé | the real skills it contains (`Python`, `SQL`), scored on those alone |
| a full résumé | the full grounded skill set + trajectory + adjacency |

### The provenance gate

The grounding harness guards what the pipeline concludes from a real document.
[`backend/scripts/qa_provenance.py`](backend/scripts/qa_provenance.py) guards how
numbers are written down, on both sides of the wire: it **fails the build when a
UI surface renders a number the API payload does not contain, or when the API
serves a measurement nothing measured**. It is a required CI job.

It covers both sides because a made-up number can start on either one. The gate
flags seven shapes: constant arithmetic on a displayed value, non-zero fallbacks,
hardcoded `%`/`ms` literals in rendered text, timer-driven progress, numeric
literals passed to value-bearing JSX props, numeric literals served under a
measurement name, and non-zero numeric defaults declared on a served model.
[`backend/tests/test_provenance.py`](backend/tests/test_provenance.py) tests it
against real examples.

The gate checks where a number comes from. Whether its label is right still takes
a person, so labels say what was measured: the share of agents that finished, for
example, is not called "AI confidence".

Exemptions live in one allowlist and each one requires a written reason. It is
currently empty.

---

## Features

| Capability | What it does | How |
|---|---|---|
| **Adjacent Skill Intelligence** | Ranks skills you don't have but are well-positioned to learn | Real MiniLM cosine similarity over a skill graph; `learn_probability` is an explicit documented weighted sum |
| **Career Trajectory** | Current role → ranked next roles with readiness + horizon | Interpretable weighted skill-overlap vs role core skills; horizon is a labelled heuristic |
| **Per-score Explainability** | Every score carries `value`, the literal weighted `contributors`, `method`, a grounded `rationale`, `confidence`, and `data_provenance` | Scores are explicit weighted sums → contributors are the *literal* decomposition; the LLM only phrases the rationale (and is guarded against introducing factors) |
| **Responsible-AI gate** | Never invents a skill; scores only on job-related facts | Content-sufficiency gate (above) + scoring depends ONLY on `skills` / `experience_years` / `role_history`, emitting `bias_warnings` for any disallowed proxy |
| **Workforce Intelligence** | Many résumés → skill coverage, gaps, internal-mobility candidates **with evidence drill-down** | Aggregates the interpretable readiness model; demo set is clearly-labelled synthetic |
| **Multi-agent orchestration** | A LangGraph `StateGraph` over the engines | The original deterministic agents are kept as the tools each node calls |

---

## How it works

### Multi-agent graph (LangGraph)

```mermaid
flowchart TD
  START(["Resume text"]) --> A1["Resume Intelligence: grounded skills, experience, education"]
  A1 --> A2["Skill Intelligence: embed skills, build graph, adjacent skills"]
  A2 --> A3["Career Trajectory: rank roles, transitions, horizon"]
  A2 --> A4["Transparency: per-score why-decomposition + bias check"]
  A3 --> A5["Learning: courses, projects, certs to close gaps"]
  A4 --> A5
  A5 --> AGG["Aggregator: assemble TalentProfile result"]
  AGG --> END(["Persist + return"])
```

The content gate sits in **Resume Intelligence**: if the text isn't a usable résumé, the graph short-circuits to a clear empty result and the downstream nodes produce nothing. The original five agents (parser, skill analyzer, ATS, career, feedback) are kept as the **tools** the nodes call, and `/analysis/run` returns adjacency + trajectory + explainability.

---

## Quick start

**Requirements:** Docker + Docker Compose. No secret is strictly required — without an LLM key the app still runs with deterministic, grounded rationales.

```bash
cp .env.example .env
# Optional: set an LLM provider for nicer rationale phrasing (the numbers don't depend on it):
#   LLM_PROVIDER=openai   + OPENAI_API_KEY=...   (or gemini / anthropic)
#   leave keys blank + TESTING=1 to run fully offline with grounded fallback rationales

docker compose up --build         # builds + starts the full stack
make seed                         # build skill graph + synthetic résumés + demo users + a workforce batch
```

Then open:

| Service | URL | Notes |
|---|---|---|
| Frontend | http://localhost:5173 | the app |
| API docs | http://localhost:8000/docs | OpenAPI / Swagger |
| Postgres | localhost:**5434** | host port remapped (5432/5433 are commonly taken) |
| Redis | localhost:**6381** | host port remapped (6379/6380 commonly taken) |

Demo login after `make seed`: **admin@talentgraph.ai** / **Admin123!** (or register a new user).

> **Notes**
> - **First build is large/slow:** the backend installs **CPU-only `torch`** (from the PyTorch CPU index — no CUDA/nvidia wheels) for local `sentence-transformers` embeddings. The request path itself only needs `numpy`.
> - **Embedding cache:** the binary vector cache (`*.npy`) is git-ignored and regenerated by `make seed` / `python scripts/build_skill_graph.py`. The committed `skill_graph.json` keeps the app and tests working without re-embedding.
> - The stateless talent endpoints (`/talent/adjacency`, `/talent/trajectory`, `/talent/skill-graph`) need **no database**.

### Tests

```bash
cd backend && TESTING=1 .venv/bin/python -m pytest -q     # incl. the grounding harness
```

`tests/test_integration_api.py` drives the real HTTP stack against a real
database — register, login, upload, `/analysis/run`, admin analytics — with
nothing mocked but the LLM. It uses a throwaway SQLite file by default; point it
at Postgres to run the same file against the real types:

```bash
TEST_DATABASE_URL=postgresql+asyncpg://sra_user:sra_password@localhost:5434/smart_resume \
  .venv/bin/python -m pytest -q tests/test_integration_api.py
```

CI sets `TEST_DATABASE_URL` to a `postgres:15` service container, so every push
runs these against Postgres rather than the SQLite approximation.

Frontend component tests (vitest + Testing Library, jsdom):

```bash
cd frontend && npm test
```

They cover the score panels and the boundary that keeps a
render throw from blanking the page: the score radar (asserting it renders
nothing that is not derivable from its props), the confidence bar (asserting
0.62 reads as 62%, not 1%, and that a missing confidence renders an em dash
rather than a placeholder), and the error boundary.

---

## Key endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/analysis/run` | Analyze an uploaded résumé (or `insufficient_content` when the file is not a usable résumé) |
| POST | `/talent/adjacency` | Adjacent skills + explainability |
| POST | `/talent/trajectory` | Current role → ranked next roles |
| POST | `/talent/skill-graph` | Colour-coded nodes/edges for the graph view |
| GET  | `/talent/explain/{score_id}` | The full decomposition of any stored score |
| GET  | `/talent/fairness` | The scoring allowlist + governance statement |
| POST | `/workforce/demo` · `/workforce/batch` | Org-level aggregate over the synthetic set / uploaded PDFs |

### Rate limiting

Two endpoints are limited per client IP — login, because it is the
credential-guessing surface, and upload, because every accepted file is written
to disk and run through the whole agent pipeline.

| Setting | Default | Applies to |
|---|---|---|
| `RATE_LIMIT_LOGIN` | `5/minute` | `POST /auth/login`, `POST /auth/login/json` |
| `RATE_LIMIT_UPLOAD` | `10/minute` | `POST /resume/upload` |
| `RATE_LIMIT_ENABLED` | `true` | kill switch for the whole limiter |

Counters live in Redis (`REDIS_URL`) so a limit means the same thing across
every worker. If Redis is unreachable the limiter degrades to per-process
in-memory counters and logs a warning rather than failing requests or blocking
startup — a weaker limit beats an outage. Limits are disabled under `TESTING=1`
so the suite stays order-independent. Over-limit requests get `429` with the
same JSON envelope (`detail` + `request_id`) as every other error.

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

## Data & Methodology — what's real vs. illustrative

**Real / computed:**
- **Embeddings** — `all-MiniLM-L6-v2` (sentence-transformers), local CPU. Real vectors, real cosine similarities.
- **Skill graph** — literal top-k of those cosine similarities (k=8, threshold 0.35): ~2,800 edges over 712 skills.
- **`learn_probability`** — explicit weighted sum: `0.60·mean_cosine_to_held + 0.25·support_factor + 0.15·prerequisite_factor`.
- **Role readiness** — interpretable weighted overlap vs a role's core skills (held = full credit, missing-but-adjacent = 0.4×, missing = gap). Readiness equals the sum of positive contributions. A role at 0.0 readiness — not one core skill held or adjacent — is never named as a "best-fit current role": skills that match nothing in the catalogue return no role and no trajectory, with the reason on the payload. Ranking zeros by title similarity, or by the order roles happen to sit in the JSON file, is not an inference.
- **Skill extraction** — grounded: every reported skill appears verbatim in the résumé text; the content gate rejects non-résumé input.

**Illustrative / synthetic (labelled as such in-app and in API provenance):**
- **Skill & role ontology** — 712 skills / 82 roles, *LLM-curated, illustrative* (structure inspired by public ESCO/O*NET taxonomies; not trained on or copied from proprietary data).
- **Career adjacencies & the time horizon** — typical industry transitions / a documented bucketed heuristic, not a statistical forecast.
- **Workforce demo résumés** — 20 synthetic personas, no real personal data.

---

## Tech stack

FastAPI (async) · SQLAlchemy 2 / PostgreSQL · LangGraph · sentence-transformers (MiniLM, CPU) · Gemini / OpenAI / Anthropic for rationale phrasing (single config switch) · React 18 + Vite + Tailwind + Zustand + Recharts + React Flow + framer-motion · Docker Compose.

## Deployment

[`DEPLOY.md`](DEPLOY.md) covers Render for the backend and Postgres, and Vercel for the frontend.
