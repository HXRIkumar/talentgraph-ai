# TalentGraph AI

> An explainable talent-intelligence platform: extracts a **grounded** skill profile from a résumé, models skills in an **embedding-based graph**, surfaces **adjacent skills** and **career trajectories**, and **explains every score** — built as a multi-agent pipeline.

TalentGraph AI reads a résumé (or many), extracts a skill profile **grounded in the résumé's own text**, places those skills in an embedding-based skill graph, surfaces the adjacent skills a person is positioned to learn, predicts career trajectories (current role → next roles with an interpretable readiness and a rough horizon), and for *every* recommendation returns a transparent decomposition of the score plus a fairness check. A batch mode aggregates many résumés into a **Workforce Intelligence** view. The whole thing runs as an orchestrated **multi-agent graph (LangGraph)**.

`FastAPI · React · sentence-transformers · LangGraph · PostgreSQL · Docker`

**Portfolio case study:** [hxri.dev/work/talentgraph-ai](https://hxri.dev/work/talentgraph-ai)

---

## The interesting part: it refuses to fabricate

The hard engineering here wasn't adding features — it was making the system **honest**.

An early version would happily return *"8 skills present"* with scores for a **blank PDF**, and read *"Plan C"* / *"go to the store"* in a cooking recipe as the skills **C** and **Go**. That's exactly the failure mode a hiring-AI product cannot ship.

So TalentGraph AI has a **content-sufficiency gate** and **evidence-grounded extraction**:

- A blank, unreadable, or non-résumé file returns an honest **`insufficient_content`** state — **zero skills, zero scores, no trajectory** — with a plain-language reason, instead of inventing data.
- Every extracted skill must be **provably present in the résumé text**; ambiguous single-token matches (`C`, `R`, `Go`) are dropped unless corroborated.
- Every number shown is either computed by a documented, interpretable function, or **clearly labelled illustrative / synthetic**. Provenance travels with every response.

This is verified by an **adversarial QA harness** (`blank` / `not_a_resume` / `keyword_stuffed` / `stuffed_resume` / `sparse_resume` / `strong_resume`) that runs the real pipeline end-to-end — see [`backend/tests/test_grounding.py`](backend/tests/test_grounding.py).

| Upload | What it returns |
|---|---|
| blank PDF | `insufficient_content` · 0 skills · 0 scores |
| a recipe (non-résumé) | `insufficient_content` · 0 skills (no `C`/`Go`/`R` false positives) |
| pure keyword stuffing | `insufficient_content` · 0 skills · 0 scores — a wall of technology names is not a person |
| a real résumé repeating one skill 40× | the skill **once**, and no higher a score than the same résumé saying it once |
| a sparse résumé | the real skills it contains (`Python`, `SQL`), honest scores |
| a full résumé | the full grounded skill set + trajectory + adjacency |

### The provenance gate

The grounding harness guards what the pipeline concludes from a real document.
[`backend/scripts/qa_provenance.py`](backend/scripts/qa_provenance.py) guards how
numbers are written down, on both sides of the wire: it **fails the build when a
UI surface renders a number the API payload does not contain, or when the API
serves a measurement nothing measured**. It is a required CI job.

It exists because the claim above was, for a while, not true. The score radar
computed its axes as arithmetic on two unrelated scores (`resume_score + 5`,
`ats_score - 5`) and fell back to 50/45/40/55/60 when the payload was empty; the
AI Lab marched a `setInterval` across five agents that had not reported anything;
and the admin dashboard reported a conversion rate of `30.0` that was a literal
in the service. All three passed review. All three shipped.

The first two are frontend shapes, and the third is why the gate does not stop at
the frontend: `conversion_rate=30.0` reaches the user through `{stats.conversion_rate}%`,
a render with nothing wrong with it. That number lived in two places — the
service passed it and `AdminAnalyticsResponse` declared it as the field's
default — so removing either copy alone still serves 30.0, and each needs its own
rule. The gate flags seven shapes — constant arithmetic on a displayed value,
non-zero fallbacks, hardcoded `%`/`ms` literals in rendered text, timer-driven
progress, numeric literals passed to value-bearing JSX props, numeric literals
served under a measurement name, and non-zero numeric defaults declared on a
served model — and
[`backend/tests/test_provenance.py`](backend/tests/test_provenance.py) pins it
against the exact code that shipped, so the check is known to catch the bugs
that motivated it rather than merely claimed to.

What the gate cannot see is a number whose source is real but whose *label* is
not. `ai_confidence` is the share of pipeline agents that completed without
raising; shown as "AI Confidence" it read as certainty about the result, so a
non-résumé reported 100% next to zero skills and zero scores. Every rule passes
it, because it genuinely is derived. The card now says what was measured.

Exemptions live in one allowlist and each one requires a written reason. It is
currently empty.

---

## Features

Led by the talent-intelligence capabilities; the ATS résumé score is intentionally secondary.

| Capability | What it does | How (honest) |
|---|---|---|
| **Adjacent Skill Intelligence** | Ranks skills you don't have but are well-positioned to learn | Real MiniLM cosine similarity over a skill graph; `learn_probability` is an explicit documented weighted sum |
| **Career Trajectory** | Current role → ranked next roles with readiness + horizon | Interpretable weighted skill-overlap vs role core skills; horizon is a labelled heuristic |
| **Per-score Explainability** | Every score carries `value`, the literal weighted `contributors`, `method`, a grounded `rationale`, `confidence`, and `data_provenance` | Scores are explicit weighted sums → contributors are the *literal* decomposition; the LLM only phrases the rationale (and is guarded against introducing factors) |
| **Responsible-AI gate** | Refuses to fabricate; fairness allowlist | Content-sufficiency gate (above) + scoring depends ONLY on `skills` / `experience_years` / `role_history`, emitting `bias_warnings` for any disallowed proxy |
| **Workforce Intelligence** | Many résumés → skill coverage, gaps, internal-mobility candidates **with evidence drill-down** | Aggregates the interpretable readiness model; demo set is clearly-labelled synthetic |
| **Multi-agent orchestration** | A LangGraph `StateGraph` over the engines | The original deterministic agents are kept as the tools each node calls |

---

## Architecture

### From keyword tool → talent intelligence

```mermaid
flowchart LR
  subgraph CUR["Before (résumé keyword tool)"]
    R1["Resume PDF"] --> P1["Parse"] --> A1["ATS score"] --> S1["Suggestions"]
  end
  subgraph TGT["TalentGraph AI"]
    R2["Resume PDF"] --> P2["Parse + grounded skill extract"]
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
  START(["Resume text"]) --> A1["Resume Intelligence: grounded skills, experience, education"]
  A1 --> A2["Skill Intelligence: embed skills, build graph, adjacent skills"]
  A2 --> A3["Career Trajectory: rank roles, transitions, horizon"]
  A2 --> A4["Transparency: per-score why-decomposition + bias check"]
  A3 --> A5["Learning: courses, projects, certs to close gaps"]
  A4 --> A5
  A5 --> AGG["Aggregator: assemble TalentProfile result"]
  AGG --> END(["Persist + return"])
```

The content gate sits in **Resume Intelligence**: if the text isn't a usable résumé, the graph short-circuits to the honest empty state and the downstream nodes produce nothing. The original five agents (parser, skill analyzer, ATS, career, feedback) are kept as the **tools** the nodes call — a refactor, not a rewrite — so the legacy `/analysis/run` flow still works and now also returns adjacency + trajectory + explainability.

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

They cover the two panels that fabricated numbers and the boundary that keeps a
render throw from blanking the page: the score radar (asserting it renders
nothing that is not derivable from its props), the confidence bar (asserting
0.62 reads as 62%, not 1%, and that a missing confidence renders an em dash
rather than a placeholder), and the error boundary.

---

## Key endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/analysis/run` | Analyze an uploaded résumé (grounded; honest `insufficient_content` when applicable) |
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

No inflated claims, no fake metrics, no model "trained on millions of careers." The honesty *is* the product.

---

## Tech stack

FastAPI (async) · SQLAlchemy 2 / PostgreSQL · LangGraph · sentence-transformers (MiniLM, CPU) · Gemini / OpenAI / Anthropic for rationale phrasing (single config switch) · React 18 + Vite + Tailwind + Zustand + Recharts + React Flow + framer-motion · Docker Compose.

## Project docs
[`DECISIONS.md`](DECISIONS.md) — every engineering default & why · [`BUILD_LOG.md`](BUILD_LOG.md) — phase-by-phase log · [`CODEBASE_MAP.md`](CODEBASE_MAP.md) — repo map · [`DEPLOY.md`](DEPLOY.md) — Render + Vercel guide · [`INTERVIEW_KIT.md`](INTERVIEW_KIT.md) — demo script & talking points.

> Provenance: built on top of an earlier résumé-analyzer scaffold and transformed into TalentGraph AI; see `build.md` for the full plan.
