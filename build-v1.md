# build.md — TalentGraph AI

**Project:** Transform `Smart-Resume-Analyzer-AI-Powered-Multi-Agent-Platform` into **TalentGraph AI**, an explainable talent-intelligence platform.
**Owner:** Hari (`HXRIkumar`)
**Executor:** Autonomous coding agent (Claude Code), running unattended overnight.
**Source repo:** `https://github.com/HXRIkumar/Smart-Resume-Analyzer-AI-Powered-Multi-Agent-Platform.git`
**Scope legend:** ✅ build now · ⚠️ stretch / only if time remains.

> **Honesty rule for this build.** Eightfold's moat is 1.6B+ *real* career trajectories. We are not faking that. Every number the app shows must be either (a) computed from a real, interpretable function, or (b) clearly labelled "illustrative / synthetic data." Never present heuristic outputs as if they were trained on proprietary data. This is a feature, not a limitation — explainability and honest provenance are exactly Eightfold's "Responsible AI" pitch.

---

## 0. How to read and execute this file

You are running unattended. The human is asleep. Follow the **Autonomous Operating Protocol** (section 1) exactly. Work through the phases (section 4) in order. Commit after every phase. Keep `BUILD_LOG.md` updated. Park anything that needs the human in `answer-this.md` and keep moving on independent work.

Do **not** wait for permission to proceed on anything that has a reasonable default. Pick the default, record it in `DECISIONS.md`, and continue.

---

## 1. Autonomous Operating Protocol

### 1.1 The three buckets
Every time you hit a decision, sort it into one bucket:

| Bucket | What it is | What you do |
|---|---|---|
| **DECIDE** | Has a sane default (library choice, file layout, naming, copy text, color, sample data) | Pick the default, log it in `DECISIONS.md`, keep going. Never stop. |
| **PARK** | A genuine preference question that does not block other work (e.g. "do you prefer Sankey or timeline for trajectories?") | Implement the most reasonable option now, log the question under **Non-blocking questions** in `answer-this.md`, keep going. |
| **STOP** | Truly blocks and only the human can resolve it (see 1.3) | Write it under **🔴 BLOCKERS** at the top of `answer-this.md`, then *skip that task and continue with everything else that is independent of it.* Do not idle. |

> A STOP never means "stop the whole build." It means "stop *that one thread*." There is almost always parallel work available.

### 1.2 Per-phase loop
For each phase:
1. Re-read the phase's acceptance criteria.
2. Implement.
3. Run the relevant tests / start the service / hit the endpoint to self-verify.
4. Fix until criteria pass (max 3 focused attempts per failing item; if still failing, log it in `answer-this.md` under **Stuck** and move on).
5. `git add -A && git commit -m "<conventional message>"`.
6. Append a dated entry to `BUILD_LOG.md`: what was done, what passed, what was parked.

### 1.3 Things you must STOP on (and never do yourself)
These require the human or are off-limits to an agent:
- Entering or generating **API keys, secrets, passwords, OAuth credentials, tokens**. You may *write code that reads them from env vars* and *add placeholders to `.env.example`*, but never invent real secret values and never paste real ones anywhere.
- **Creating accounts** or signing up for any service (Render, Vercel, Gemini, Anthropic, Google Cloud).
- **Spending money** / enabling paid tiers.
- **Pushing to remote** (`git push`), opening PRs, or changing repo visibility/permissions — commit locally only; the human pushes.
- **Deleting** the user's data or force-pushing.
- Deploying to a live public URL.

For all of these: write the exact step-by-step instructions the human must run, into `answer-this.md`, and continue building everything that does not depend on them. The app must run **fully locally with a free Gemini key** so none of these block the core build.

### 1.4 Files you maintain
- `BUILD_LOG.md` — append-only progress journal, one entry per phase + notable events.
- `DECISIONS.md` — every default you chose and why (one line each).
- `answer-this.md` — see the template the human seeded; keep its three sections current.
- `CODEBASE_MAP.md` — produced in Phase 0; a map of the repo so you don't re-explore.

### 1.5 Quality bar
- Every new backend function/module gets at least one test.
- Every new API endpoint is documented in the README and appears in `/docs` (FastAPI auto).
- No feature ships without an **explainability payload** (see section 3.3) — that is the product's whole thesis.
- The app must build and run via `docker compose up --build` from a clean clone with only `GEMINI_API_KEY` set.

---

## 2. Target product in one paragraph

TalentGraph AI ingests a résumé (or many), extracts a skill profile, places those skills in an **embedding-based skill graph**, surfaces **adjacent skills** the person is well-positioned to learn, predicts **career trajectories** (current role → next roles with a confidence and a rough horizon), and for *every* recommendation produces a transparent **"why"** decomposition plus a fairness check. A batch mode aggregates many résumés into a **Workforce Intelligence** view (skill coverage, gaps, internal-mobility candidates). The whole pipeline runs as an orchestrated **multi-agent graph**. Tagline: *"We read adjacent skills and forecast trajectories to reveal potential that keyword matching misses."*

### 2.1 Naming / rebrand
- Product name: **TalentGraph AI**.
- Keep the GitHub repo name as-is (renaming is a STOP — human-only). Change all *in-app* and *README* branding to TalentGraph AI.
- Internal package/module names: leave Python import paths working; rebrand user-facing strings, page titles, README, and the OpenAPI title.

---

## 3. Architecture

### 3.1 Current vs. target data flow

```mermaid
flowchart LR
  classDef actionNode fill:#0E7C66,stroke:#0A5C4C,stroke-width:2px,color:#FFFFFF;
  classDef dataNode fill:#6C3483,stroke:#4A235A,stroke-width:2px,color:#FFFFFF;
  classDef termNode fill:#2C3E50,stroke:#1B2631,stroke-width:2px,color:#FFFFFF;
  classDef extNode fill:#566573,stroke:#2C3E50,stroke-width:2px,color:#FFFFFF;

  subgraph CUR["Current (2024 resume tool)"]
    R1["Resume PDF"]:::termNode --> P1["Parse"]:::actionNode --> A1["ATS score"]:::actionNode --> S1["Suggestions"]:::dataNode
  end

  subgraph TGT["Target (TalentGraph AI)"]
    R2["Resume PDF"]:::termNode --> P2["Parse + skill extract"]:::actionNode
    P2 --> G2["Skill graph + adjacency"]:::actionNode
    G2 --> C2["Career trajectory"]:::actionNode
    C2 --> X2["Explainability + fairness"]:::actionNode
    X2 --> L2["Learning path"]:::actionNode
    L2 --> D2["Talent / Workforce dashboard"]:::dataNode
  end
```

### 3.2 Multi-agent graph (LangGraph)

Refactor the existing 5 sequential agents into a `StateGraph`. Shared state object carries everything; nodes read/write typed fields. Career and Transparency can run after Skill Intelligence; Learning consumes both.

```mermaid
flowchart TD
  classDef actionNode fill:#0E7C66,stroke:#0A5C4C,stroke-width:2px,color:#FFFFFF;
  classDef decisionNode fill:#E67E22,stroke:#B9651A,stroke-width:2px,color:#FFFFFF;
  classDef dataNode fill:#6C3483,stroke:#4A235A,stroke-width:2px,color:#FFFFFF;
  classDef termNode fill:#2C3E50,stroke:#1B2631,stroke-width:2px,color:#FFFFFF;

  START(["Resume text"]):::termNode --> A1["Resume Intelligence Agent: skills, experience, education"]:::actionNode
  A1 --> A2["Skill Intelligence Agent: embed skills, build graph, adjacent skills"]:::actionNode
  A2 --> A3["Career Trajectory Agent: rank roles, transitions, horizon"]:::actionNode
  A2 --> A4["Transparency Agent: per-score why-decomposition + bias check"]:::actionNode
  A3 --> A5["Learning Agent: courses, projects, certs to close gaps"]:::actionNode
  A4 --> A5
  A5 --> AGG["Aggregator: assemble TalentProfile result"]:::dataNode
  AGG --> END(["Persist + return"]):::termNode
```

> Keep the *old* deterministic functions (parser, skill detector, scorer) as the **tools** the agents call. LangGraph orchestrates; it does not replace the working logic. This is a refactor, not a rewrite — preserve all passing tests.

### 3.3 The explainability contract (cross-cutting, mandatory)
Every score the system emits (role readiness, match %, adjacency probability) must be returned with this shape:

```json
{
  "value": 0.82,
  "label": "Platform Engineer readiness",
  "contributors": [
    {"factor": "Docker", "direction": "positive", "weight": 0.18, "evidence": "present in resume"},
    {"factor": "Kubernetes", "direction": "negative", "weight": -0.12, "evidence": "not found"}
  ],
  "method": "interpretable weighted skill-overlap (not a black box)",
  "rationale": "<one short LLM sentence grounded ONLY in the contributors above>",
  "confidence": "medium",
  "data_provenance": "skill ontology v1 (public ESCO/O*NET-derived) + MiniLM embeddings"
}
```
Because the scoring function is an explicit weighted sum, contributors are computed by **literally decomposing the score** — not guessed. The LLM only phrases the rationale; it must not introduce factors not in `contributors`.

### 3.4 New / changed data model

```mermaid
erDiagram
  USERS ||--o{ RESUMES : owns
  RESUMES ||--|| TALENT_PROFILES : produces
  TALENT_PROFILES ||--o{ ROLE_READINESS : has
  TALENT_PROFILES ||--o{ ADJACENT_SKILLS : has
  SKILLS ||--o{ SKILL_EDGES : relates
  WORKFORCE_BATCHES ||--o{ RESUMES : groups

  TALENT_PROFILES {
    uuid id PK
    uuid resume_id FK
    json skills
    json experience
    json education
    json explainability
    string data_provenance
    timestamp created_at
  }
  ROLE_READINESS {
    uuid id PK
    uuid profile_id FK
    string role
    float readiness
    int horizon_months
    json contributors
    string rationale
  }
  ADJACENT_SKILLS {
    uuid id PK
    uuid profile_id FK
    string skill
    float learn_probability
    json prerequisites
  }
  SKILLS {
    int id PK
    string name
    string category
    json embedding_ref
  }
  SKILL_EDGES {
    int id PK
    int src FK
    int dst FK
    float similarity
    string edge_type
  }
  WORKFORCE_BATCHES {
    uuid id PK
    uuid owner_id FK
    string name
    json aggregate_stats
    timestamp created_at
  }
```

Add these tables via a **new Alembic migration** (never edit existing migrations). Keep existing `analysis_results` table; new features write to the new tables so old flows keep passing tests.

---

## 4. Build phases

> Each phase ends with a commit. Self-verify before committing. Park blockers, keep moving.

### Phase 0 — Ingest & baseline ✅
**Goal:** clone, understand, get the existing app running green.
- Clone the repo into the working directory (the human created the folder; clone *into* it).
- Read every file under `backend/app` and `frontend/src`. Produce `CODEBASE_MAP.md`: module → responsibility, key functions, current test list.
- Create `.env` from `.env.example`. Set placeholders for everything except `GEMINI_API_KEY`, which the human must supply (STOP item — see `answer-this.md`). The app must still boot enough to run tests with a dummy key; if Gemini is required at import time, make the Gemini client lazy/mocked under a `TESTING` env flag.
- `docker compose up --build`; confirm backend + frontend start. If Docker is unavailable in this environment, fall back to local `uvicorn` + `vite` and note it in `BUILD_LOG.md`.
- Run the existing test suite; record pass/fail baseline. Do **not** "fix" pre-existing failures yet — just record them.
- **Acceptance:** `CODEBASE_MAP.md` exists; baseline test result recorded; app boots (or precise boot blocker logged).
- **Commit:** `chore: baseline ingest + codebase map`

### Phase 1 — Skill & role ontology (the data layer) ✅
**Goal:** honest, public-data-derived skill/role knowledge base. No proprietary data.
- Create `backend/app/talent/ontology/`.
- Build `skills.json`: 600–1000 skills with `{name, category, aliases, short_description}`. Seed from public sources where fetchable (ESCO, O*NET occupation/skill lists). If network is restricted to the allowed domains only, generate a high-quality curated set with the LLM and **clearly mark provenance as "LLM-curated, illustrative"** in `DECISIONS.md` and in `data_provenance`.
- Build `roles.json`: 40–80 roles with `{title, core_skills[], typical_prior_roles[], typical_next_roles[], family}`.
- Embed every skill `name + short_description` with `sentence-transformers` model `all-MiniLM-L6-v2` (free, runs locally, CPU-fine). Cache vectors to `skills_embeddings.npy` + an id index. Add `sentence-transformers` to `backend/requirements`.
- Build the **skill graph** offline: cosine similarity between skill vectors; keep top-k (k=8) neighbors per skill above a threshold; store as `SKILL_EDGES`. Add a script `scripts/build_skill_graph.py` and wire it into `make seed`.
- **Acceptance:** running the build script produces embeddings + a graph with sensible neighbors (e.g. "Docker" near "Kubernetes", "Containerization"); a unit test asserts a few known-good neighbor pairs.
- **Commit:** `feat(talent): public skill+role ontology, embeddings, skill graph`

### Phase 2 — Adjacent Skill Intelligence engine ✅
**Goal:** given a skill set, return adjacent skills with a learnability probability and prerequisites.
- `backend/app/talent/adjacency.py`:
  - `adjacent_skills(present: list[str]) -> list[AdjacentSkill]`: from the present skills' graph neighborhoods, rank candidate skills the person does **not** yet have by (a) mean similarity to held skills, (b) how many held skills are prerequisites. Output `learn_probability` as an explicit, documented formula (NOT a mystery number).
  - Each result carries the explainability contract (3.3): which held skills make it adjacent.
- Endpoint `POST /talent/adjacency` (auth required) → `{present_skills}` → ranked adjacent skills.
- **Acceptance:** for input `[Python, FastAPI, MySQL, Docker]`, output includes infra/cloud skills (Kubernetes, Terraform, AWS) with explanations referencing Docker/Python; unit test asserts presence + that every item has non-empty `contributors`.
- **Commit:** `feat(talent): adjacent-skill intelligence with explainability`

### Phase 3 — Career Trajectory engine ✅
**Goal:** current role(s) → ranked next roles with readiness, horizon, and why.
- `backend/app/talent/trajectory.py`:
  - Infer current role from resume (most recent title → nearest role in `roles.json` by embedding).
  - `role_readiness(profile, role)`: interpretable weighted overlap of profile skills (and *credited* adjacent skills at a discount, e.g. 0.4×) against `role.core_skills`. Returns value + `contributors` (each core skill present/missing with its weight).
  - `next_roles(profile)`: candidates from `typical_next_roles` of the current role's family + any role with readiness above a floor; rank by readiness.
  - `horizon_months(readiness, gap_size)`: documented heuristic (e.g. larger missing-skill gap → longer horizon, bucketed to 6/12/18/24). **Label it a heuristic in `method`.**
- Endpoint `POST /talent/trajectory` → ranked next roles, each with the full explainability payload.
- **Acceptance:** backend-developer-like input yields Platform/MLOps/Infra-type next roles with readiness %, horizon, and a grounded rationale; test asserts ordering by readiness and presence of contributors + the heuristic disclaimer.
- **Commit:** `feat(talent): career-trajectory engine with grounded explanations`

### Phase 4 — Explainability + fairness layer ✅
**Goal:** make 3.3 real and uniform; add a responsible-AI check.
- `backend/app/talent/explain.py`: `decompose(score_components) -> Explainability`; a single function every scorer routes through so the shape is uniform.
- `rationale_llm(contributors)`: calls the configured LLM with a strict prompt: *"Write one sentence explaining this score using ONLY these factors; do not invent any."* Add a guard that rejects/regenerates if the sentence references a skill not in `contributors`.
- Fairness/bias check `backend/app/talent/fairness.py`: scan the pipeline for proxy signals (e.g. score must not depend on name, gender-coded terms, university prestige, employment gaps). Implement as an explicit allowlist: scoring may only consume `skills`, `experience_years`, `role_history`. Emit a `bias_warnings[]` if any disallowed field would have influenced a score. Document this clearly — it is a *governance control*, not a trained debiaser.
- Add `/talent/explain/{score_id}` to fetch the decomposition for any stored score.
- **Acceptance:** every score in the system returns the full contract; a test feeds a résumé with a name + university and asserts those fields do not change the readiness score and that the allowlist is enforced.
- **Commit:** `feat(talent): uniform explainability + fairness allowlist`

### Phase 5 — LangGraph multi-agent refactor ✅
**Goal:** orchestrate the engines as the agent graph in 3.2 without breaking existing logic.
- Add `langgraph` (+ `langchain-core`) to backend requirements.
- `backend/app/agents/graph.py`: define `TalentState` (TypedDict) and the `StateGraph` wiring Resume → Skill Intelligence → {Career, Transparency} → Learning → Aggregator.
- Wrap existing deterministic functions as the tools each agent node calls. The five original agents map to nodes; add Skill Intelligence, Transparency, Learning as new nodes.
- Keep the old `pipeline.py` entry point as a thin adapter that now calls the graph, so existing routes/tests still work.
- `LLM_PROVIDER` env switch: default `gemini` (free, already wired). Allow `anthropic` if the human later adds a key. Provider chosen via a small factory; never hardcode.
- ⚠️ LangSmith tracing behind an optional env var (off by default; do not require an account).
- **Acceptance:** `POST /analysis/run` produces a result that now includes adjacency + trajectory + explainability; existing analysis tests still pass; a new test runs the graph end-to-end on a sample résumé.
- **Commit:** `refactor(agents): orchestrate engines via LangGraph state graph`

### Phase 6 — Workforce Intelligence (batch) ✅
**Goal:** many résumés → org-level intelligence.
- `POST /workforce/batch` (multipart, N PDFs, ≤ a sane cap like 50) → runs each through the graph, stores a `WORKFORCE_BATCHES` row with aggregate stats:
  - Skill distribution (counts), top present skills, top missing vs. a target skill set (optional uploaded JD or chosen role family).
  - Internal-mobility candidates: people whose readiness for an understaffed target role ≥ threshold.
  - Promotion-ready count, "potential X engineers" counts — each with the résumé ids that justify it (explainability at the aggregate level too).
- `GET /workforce/batch/{id}` → the aggregate.
- Use a sample dataset of ~15–25 synthetic résumés (generate as PDFs in `scripts/gen_sample_resumes.py`) so the dashboard demos without the human uploading anything. Clearly label as synthetic.
- **Acceptance:** uploading the synthetic set returns a populated aggregate with traceable candidate lists; test asserts counts add up and each "ready" person links to evidence.
- **Commit:** `feat(workforce): batch talent-intelligence aggregation`

### Phase 7 — Frontend: branding + Skill Graph visualization ✅
- Rebrand to **TalentGraph AI** (logo text, titles, nav, README screenshots later).
- Add **React Flow** for the skill graph: nodes = skills (present = teal, adjacent = orange, missing-for-target = slate), edges = similarity. Interactive: click a node → side panel shows why it's adjacent (the explainability payload).
  - Use `reactflow` (already React 18 compatible). Force layout via `d3-force` or `elkjs`; pick one, log in DECISIONS.
- New page `TalentGraph.jsx` reachable from the dashboard; fetches `/talent/adjacency` for the user's latest résumé.
- **Acceptance:** graph renders, nodes are color-coded by status, clicking shows the grounded "why" panel. No console errors.
- **Commit:** `feat(ui): TalentGraph rebrand + interactive skill-graph view`

### Phase 8 — Frontend: trajectory, explainability, workforce dashboard ✅
- `CareerTrajectory.jsx`: current role → next roles as cards with readiness bar, horizon badge, and an expandable **"Why this recommendation?"** panel rendering `contributors` (green +, red −) and the rationale + provenance line.
- A reusable `<WhyPanel/>` component used everywhere a score appears (Eightfold's transparency thesis, made literal).
- `WorkforceDashboard.jsx`: upload set or load the synthetic batch → skill distribution chart (Recharts, already present), gap list, mobility-candidate table with drill-down to evidence.
- Tone down the old ATS score: keep it, but demote it from the hero spot; lead with talent intelligence.
- **Acceptance:** all three views render against live endpoints; every visible score has a working WhyPanel; synthetic workforce batch displays.
- **Commit:** `feat(ui): trajectory, universal why-panel, workforce dashboard`

### Phase 9 — Tests, seed data, docs, deploy config ✅
- Backend tests for adjacency, trajectory, explain, fairness, workforce; target meaningful coverage on the new `talent/` package.
- `scripts/seed_data.py`: extend to build the ontology + graph + synthetic résumés + one demo workforce batch, so a fresh clone has a populated demo after `make seed`.
- **Rewrite `README.md`** as TalentGraph AI: new tagline, the two mermaid diagrams (3.1, 3.2), feature list led by Adjacent Skill Intelligence / Trajectory / Explainability / Workforce, honest **Data & Methodology** section stating exactly what is real (embeddings, interpretable scoring) vs. illustrative (ontology, synthetic résumés, horizon heuristic). Keep setup instructions accurate.
- Update `docker-compose*.yml` if new services/volumes are needed (e.g. a volume for the embedding cache). Keep `GEMINI_API_KEY` the only required secret for local run.
- ⚠️ Deploy: do **not** deploy. Instead write `DEPLOY.md` with exact, copy-pasteable Render (backend) + Vercel (frontend) steps for the human, including which env vars to set. Account creation / key entry / clicking deploy are STOP items.
- **Acceptance:** `make seed && docker compose up` from clean clone gives a working demo with populated talent + workforce views using only a Gemini key; README reflects reality.
- **Commit:** `docs+test: TalentGraph README, methodology, full test pass, deploy guide`

### Phase 10 — Résumé/interview kit ✅
- Write `INTERVIEW_KIT.md`:
  - The honest one-line résumé bullet (below).
  - A 60-second demo script.
  - 10 likely Eightfold questions mapped to which part of *this* project answers them (recommendation systems, skill graphs, explainability, fairness, agentic orchestration, evaluation).
  - A short "what's real vs. simulated and why that's the responsible choice" paragraph to say out loud — this is the differentiator.
- **Résumé bullet (use this honest version, not the inflated one):**
  > *Built TalentGraph AI, an explainable talent-intelligence platform: a multi-agent (LangGraph) pipeline that extracts a skill profile, builds an embedding-based skill graph to surface adjacent skills, predicts career trajectories with an interpretable readiness model, and ships a transparent per-score "why" decomposition plus a fairness allowlist — with a workforce-level aggregation view. FastAPI · React · sentence-transformers · PostgreSQL.*
- **Commit:** `docs: interview + demo kit`

---

## 5. Dependencies to add (backend)
`sentence-transformers`, `langgraph`, `langchain-core`, `numpy` (likely present), `scikit-learn` (present). Pin versions; if a version conflicts with the existing async stack, log it in `answer-this.md` under Stuck and choose the nearest working pin.

## 6. Frontend libs to add
`reactflow`, and one of `elkjs` / `d3-force` for layout. Reuse existing Recharts, Tailwind, Zustand.

## 7. Definition of done (whole build)
- Clean clone + `GEMINI_API_KEY` + `make seed` + `docker compose up` → working app.
- Adjacency, trajectory, explainability, fairness, workforce all reachable from the UI.
- Every visible score has a grounded WhyPanel.
- README + INTERVIEW_KIT + DEPLOY docs present and accurate.
- All STOP items captured in `answer-this.md` with exact human instructions.
- `git log` shows clean per-phase commits. Nothing pushed.

## 8. If you get blocked everywhere at once
Unlikely. But if truly stuck on all active threads: write the situation at the top of `answer-this.md`, ensure the last good state is committed, and produce a `RESUME_HERE.md` describing the single next action so the human (or a fresh agent session) can continue in under a minute. Then stop cleanly rather than thrash.
