<div align="center">

# TalentGraph AI

**Hiring AI that counts only what's in the résumé, and shows the reason for every score.**

<!-- TOP PICTURE: to change the look, replace docs/images/hero.gif and keep the name. The first frame must work as a still. -->
<img src="docs/images/hero.gif" width="620" alt="One résumé says Python once, the other says it 40 times. Both score 32 out of 100. Same score: the trick earns nothing.">

<sub>Real scores from a test in this repo. The two résumés are made up.</sub>

</div>

Someone writes "Python" forty times to get past the filter. Another tool scores a person 72%, and nobody can say why.
Either way, the hiring manager is guessing. **TalentGraph counts a skill once, only if it is written in the résumé**, and
opens every score so you can see what is behind it.

- **Tricks don't work.** The résumé that says "Python" 40 times scores 32. So does the one that says it once.
- **It doesn't make things up.** Give it a blank page, a pie recipe or a wall of buzzwords, and it finds no skills, scores it zero and says why.
- **Every score opens up.** For a job, you see which skills pushed it up and which are missing. For the résumé, you see the five parts it adds up from.

<div align="center">

**[▶ Watch the demo](#watch-the-demo)** &nbsp; · &nbsp; **[Try it](#try-it)**

</div>

## Watch the demo

<!-- DEMO VIDEO: put the new video here when it is ready, and point the "Watch the demo" link at it. -->

**The skills a person has, and the ones close to them.** Click one, and the panel on the right gives the reason.

![The skill graph: the skills a person has, the skills they could learn next, and the reasons behind one score](docs/images/skill-graph.webp)

| Which job could come next, and what is missing | A whole team at once |
| --- | --- |
| ![Career trajectory](docs/images/career-trajectory.webp) | ![Workforce intelligence](docs/images/workforce-intelligence.webp) |

The people in the team view are made up, and the app says so.

---

# For engineers

[![CI](https://github.com/HXRIkumar/talentgraph-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/HXRIkumar/talentgraph-ai/actions/workflows/ci.yml)

[How it works](#how-it-works) · [Try it](#try-it) · [Full results](#full-results) · [What is real and what is illustrative](#what-is-real-and-what-is-illustrative) · [Limits](#limits) · [Case study](https://hxri.dev/work/talentgraph-ai)

## How it works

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

- **Resume Intelligence is the gate.** If the text isn't a usable résumé, the graph stops there and returns
  `insufficient_content` with a reason in plain words. The later steps then have nothing to work with and return nothing.
- **A skill must be written in the text.** Short names like `C`, `R` and `Go` are dropped unless other skills support them.
- **Scores are plain sums.** The reasons shown are the parts of the sum itself, not an explanation written afterwards. The
  résumé score adds up five parts: summary, skills, projects, formatting and experience.
- **The language model never sets a score.** It writes the advice and words the reasons, and a reason that brings in a new
  factor is rejected. Without a key, fixed rules and sentences are used.
- **Job and skill scores use only skills, years of experience and past roles.** The list of allowed inputs is served at
  `/talent/fairness`.

Every job and skill score comes with its parts:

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

### No number without a source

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

<details>
<summary><b>Main endpoints</b></summary>
<br>

| Method | Path | Purpose |
|---|---|---|
| POST | `/analysis/run` | Analyze an uploaded résumé (or `insufficient_content` when the file is not a usable résumé) |
| POST | `/talent/adjacency` | Adjacent skills + explainability |
| POST | `/talent/trajectory` | Current role → ranked next roles |
| POST | `/talent/skill-graph` | Colour-coded nodes/edges for the graph view |
| GET  | `/talent/explain/{score_id}` | The full decomposition of any stored score |
| GET  | `/talent/fairness` | The scoring allowlist + governance statement |
| POST | `/workforce/demo` · `/workforce/batch` | Org-level aggregate over the synthetic set / uploaded PDFs |

</details>

<details>
<summary><b>Rate limits</b></summary>
<br>

Two endpoints are limited per client IP: login, because that is where someone would
guess passwords, and upload, because every accepted file is written to disk and
run through the whole pipeline.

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

</details>

Built with FastAPI, SQLAlchemy 2, PostgreSQL, Redis, LangGraph, sentence-transformers, React 18, Vite, Tailwind and
React Flow. [DEPLOY.md](DEPLOY.md) covers Render for the backend and Vercel for the frontend.

## Try it

**Run the app.** You need Docker. No key is needed:

```bash
git clone https://github.com/HXRIkumar/talentgraph-ai && cd talentgraph-ai
cp .env.example .env
docker compose up --build      # the first build is large, because it installs PyTorch
make seed                      # in a second terminal: skill graph, demo users, made-up team
```

| Service | URL | Notes |
|---|---|---|
| Frontend | http://localhost:5173 | the app |
| API docs | http://localhost:8000/docs | OpenAPI / Swagger |
| Postgres | localhost:**5434** | host port remapped (5432/5433 are commonly taken) |
| Redis | localhost:**6381** | host port remapped (6379/6380 commonly taken) |

The demo login is **admin@talentgraph.ai** / **Admin123!**. To have a model word the reasons, set `LLM_PROVIDER` and its
key in `.env`. For a run with no model at all, set `TESTING=1`.

**See it refuse the tricks.** With Python 3.11, no Docker, no database and no key:

```bash
cd backend
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
TESTING=1 .venv/bin/python -m pytest -q tests/test_grounding.py
```

**Check everything:**

```bash
(cd backend && TESTING=1 .venv/bin/python -m pytest -q)
(cd frontend && npm ci && npm test)
python3 backend/scripts/qa_provenance.py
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

## Full results

The real pipeline runs on six made-up files in [test_grounding.py](backend/tests/test_grounding.py), and CI runs it on every
pull request:

| File | What it returns |
|---|---|
| Blank PDF | No skills, zero scores |
| A pie recipe that mentions "Plan C" and "go" | No skills, zero scores |
| Nothing but technology names | No skills, zero scores. A wall of names is not a person |
| A résumé that says "Python" 40 times | Python once. 32, the same as saying it once |
| The same résumé, saying "Python" once | Python and SQL. 32 |
| A full résumé | Its skills, next roles and nearby skills. 42 |

Running the same résumé twice gives the same result. There are 146 backend tests and 38 frontend tests.

## What is real and what is illustrative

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

## Limits

- **It reads what is written, not whether it is true.** Someone can still claim a skill they don't have.
- **The scores have not been checked against real hiring decisions.** They are clear sums, not proof that a person will do well.
- **The list of skills and roles is illustrative.** A model helped write it, and it covers 712 skills and 82 roles.
- **The test files are made up.** Real résumés are messier.
- **There is no public link yet.** It runs on your own machine.

## Licence

I have not chosen a licence yet, so please ask me before you reuse the code.
