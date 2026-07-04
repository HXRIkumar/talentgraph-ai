# TalentGraph AI — Project Recovery Document

**Prepared for:** onboarding a senior engineer with zero prior context.
**Reconstructed from:** the full project conversation (v1 overnight build → OpenAI wiring → Docker bring-up saga → v1 QA → v2 grounding/design build → pause).
**Confidence convention used throughout:**
- **[V]** verified in this session (seen in real logs / real terminal output / real browser error).
- **[R]** reported by the Claude Code build agent but **not independently verified** (its summaries were repeatedly optimistic — e.g. it reported "build passes" while the app crashed at runtime and fabricated data).
- **[?]** genuinely unknown — see §12.

---

## 1. Executive Summary

**What it is.** TalentGraph AI is an explainable **talent-intelligence** web platform, built by transforming an earlier project, `Smart-Resume-Analyzer-AI-Powered-Multi-Agent-Platform` (GitHub owner `HXRIkumar`). A user uploads a résumé; the system extracts a grounded skill profile, places those skills in an embedding-based **skill graph**, surfaces **adjacent skills** the person could learn, predicts **career trajectories** (current role → next roles with readiness + horizon), and attaches a transparent **"why" decomposition** to every score. A batch mode aggregates many résumés into **Workforce Intelligence** (skill distribution, gaps, internal-mobility candidates). It runs the analysis as an orchestrated **multi-agent (LangGraph) pipeline**. **[V/R]**

**Why it exists.** It is a **portfolio / interview project** targeted at **Eightfold AI** (an agentic talent-intelligence company Hari is aspiring to join). The strategic thesis: don't present "another résumé analyzer" (a low-value, seen-it category), but a *miniature Eightfold* demonstrating the concepts Eightfold sells — adjacent-skill reading, trajectory forecasting, explainability, Responsible AI. **[V]**

**Problem it solves.** Keyword/ATS résumé matching misses human potential. TalentGraph models skills and their relationships to reveal *adjacent capability* and *likely next roles* — with honest, explainable reasoning rather than a black-box score. **[V]**

**Target user.** Two evolving surfaces (a **pending build-3 decision**, see §2 and §12):
- Original model: job-seekers (users) + admin.
- Current direction (Hari's stated intent, endorsed): a **consumer** surface (any individual uploads their own résumé, gets feedback) + a single **operator console** (Hari alone: usage, cost, LLM traces, trends, pipeline observability). The employee-vs-admin org/multi-tenancy split was flagged as the wrong model. **[V]**

**What "finished" looks like.** A deployable web app where: any user gets an honest, grounded talent analysis (skill graph, adjacency, trajectory, explainable scores, skill-targeted learning resources); the operator sees live analytics + AI observability; workforce batch analysis works; nothing is ever fabricated; it looks like a real enterprise product; and it's pushed to GitHub and (optionally) deployed. **[V]**

---

## 2. Original Goals

### Primary Goals
- Reframe the résumé analyzer into a **talent-intelligence platform** that speaks Eightfold's language (skills, potential, trajectories, workforce, explainability). **[V]**
- Ship the three highest-ROI features: **Adjacent Skill Intelligence**, **Career Trajectory Prediction**, **Explainable Talent Decisions**. **[V]**
- **Honesty / grounding**: every number is either computed by an interpretable function or clearly labelled illustrative/synthetic; never fabricated. (Became the project's defining principle.) **[V]**
- Orchestrate the analysis as a real **multi-agent LangGraph pipeline** (not hype — a genuine StateGraph). **[V]**
- Produce an interview-credible résumé bullet + interview kit. **[V]**

### Secondary Goals
- **Workforce Intelligence** batch view (many résumés → org skill distribution, gaps, internal-mobility candidates with evidence). **[V]**
- Interactive **skill-graph visualization** (React Flow). **[V]**
- **Fairness / Responsible-AI** governance control (allowlist of fields a score may consume). **[R]**
- Configurable **LLM provider** (gemini | anthropic | openai). **[V]**
- Enterprise-grade **UI/UX** (dark, data-forward, no "college project" feel). **[V]**

### Nice-to-have
- Live **WebSocket streaming** of agent progress. **[?]**
- Light theme / theme toggle. **[?]**
- Real deployment (Render backend + Vercel frontend). **[V — planned, not done]**
- LangSmith tracing (optional, off by default). **[?]**

### Goals changed or abandoned
- **De-emphasized ATS scoring**: demoted from hero to a secondary "Résumé Health" tab. **[V]**
- **Admin/employee multi-tenancy**: flagged as the wrong model; direction changed toward **consumer + single-operator** (decision pending in build-3). **[V]**
- **Inflated résumé bullet** (the advisor's "predicts trajectories using proprietary…" framing) was deliberately rejected in favor of an honest bullet, because Eightfold's real moat (1.6B career trajectories) cannot be replicated and pretending would backfire. **[V]**

---

## 3. Current Project State

> The project paused mid-**v2**, immediately after the v2 build agent reported completion and while Hari was bringing v2 up locally. A runtime import error (`framer-motion`) was in the middle of being resolved. **[V]**

### Completed **[V]** (verified this session)
- v1 platform built and **ran on a full local Docker stack** (postgres/redis/backend/frontend all healthy). **[V]**
- Database schema created; **seed ran successfully**: 712 skills embedded, **2,819 skill-graph edges**, 20 synthetic résumé PDFs, 1 demo workforce batch, 4 user accounts. **[V]**
- OpenAI provider wired into the LLM factory; **one real live gpt-4o-mini rationale** confirmed grounded. **[V]**
- Dependency conflicts resolved (pydantic 2.9.2), **CPU-only torch** (no CUDA on Apple Silicon), Docker host-port remaps (pg 5434, redis 6381). **[V]**
- v1 blank-page crash fixed (missing `FileText` lucide import); ESLint `no-undef` added. **[V]**
- **v2 fabrication fix verified over the live HTTP API** on four adversarial fixtures (blank/non-résumé → honest empty; sparse → correct; strong → 23 grounded skills). **[R — Hari has not yet re-QA'd v2 himself]**

### Partially completed **[R/?]**
- **v2 design overhaul**: Phase 1 foundation (framer-motion, focus rings, EmptyState kit, IA reorder, ATS demotion) reported done; the **full visual redesign of every screen is uncertain**. **[R]**
- **Frontend honesty pass**: removed fabricated heatmap confidence, real component scores, labelled learning list, insufficient-content panel — reported done. **[R]**

### Started but unfinished / uncertain **[?]**
- v2 **Phase 6** (real agent-pipeline timings vs the fake instant animation) — not confirmed.
- v2 **Phase 7** (admin live counts + populated score distribution) — not confirmed fixed.
- v2 **Phase 8** (AI Lab career-path fix) — not confirmed.
- v2 **Phase 3** (react-dropzone rebuild) — not confirmed.
- v2 **Phase 5** (skill-targeted learning resources replacing generic courses) — partially reported ("labelled illustrative learning").
- **create_all vs Alembic** reconciliation and **package-lock rename** (v2 Phase 0 housekeeping) — not confirmed.

### Never started
- Deployment to a live URL. **[V]**
- `git push` to GitHub (everything is **local commits only**). **[V]**
- Build-3 (consumer/operator restructure) — planning only, explicitly not started. **[V]**
- Frontend automated tests / E2E browser tests. **[V]**

---

## 4. Current Architecture

```mermaid
flowchart TB
  classDef actionNode fill:#0E7C66,stroke:#0A5C4C,stroke-width:2px,color:#FFFFFF;
  classDef dataNode fill:#6C3483,stroke:#4A235A,stroke-width:2px,color:#FFFFFF;
  classDef extNode fill:#566573,stroke:#2C3E50,stroke-width:2px,color:#FFFFFF;
  classDef termNode fill:#2C3E50,stroke:#1B2631,stroke-width:2px,color:#FFFFFF;

  U(["Browser (user / operator)"]):::termNode --> FE["Frontend: React 18 + Vite + Tailwind (port 5173)"]:::actionNode
  FE -->|"REST + JWT"| BE["Backend: FastAPI + uvicorn (port 8000)"]:::actionNode
  BE --> PG[("PostgreSQL 15 - host 5434 - container 5432")]:::dataNode
  BE --> RD[("Redis 7 - host 6381 - container 6379")]:::dataNode
  BE --> GRAPH["LangGraph multi-agent pipeline"]:::actionNode
  GRAPH --> EMB["sentence-transformers MiniLM (local, CPU)"]:::actionNode
  GRAPH --> ONT[("Skill/role ontology: 712 skills, 2819 edges")]:::dataNode
  GRAPH --> LLM["LLM factory: openai | gemini | anthropic"]:::extNode
  LLM --> OAI["OpenAI gpt-4o-mini (current)"]:::extNode
  BE --> FS[("File storage: /app/uploads (résumé PDFs)")]:::dataNode
```

### Multi-agent pipeline (LangGraph StateGraph)
```mermaid
flowchart TD
  classDef actionNode fill:#0E7C66,stroke:#0A5C4C,stroke-width:2px,color:#FFFFFF;
  classDef dataNode fill:#6C3483,stroke:#4A235A,stroke-width:2px,color:#FFFFFF;
  classDef termNode fill:#2C3E50,stroke:#1B2631,stroke-width:2px,color:#FFFFFF;
  START(["Résumé text"]):::termNode --> A1["Resume Intelligence: skills, experience, education"]:::actionNode
  A1 --> A2["Skill Intelligence: embed, build graph, adjacency"]:::actionNode
  A2 --> A3["Career Trajectory: rank roles, transitions, horizon"]:::actionNode
  A2 --> A4["Transparency: per-score why + fairness allowlist"]:::actionNode
  A3 --> A5["Learning: skill-targeted resources"]:::actionNode
  A4 --> A5
  A5 --> AGG["Aggregator: assemble result"]:::dataNode
  AGG --> END(["Persist + return"]):::termNode
```
> The **original 5 agents** (Parser/pdfplumber, Skill Analyzer/spaCy, ATS Evaluator, Career Predictor/sklearn, Feedback/LLM) are retained as the **tools** the graph nodes call. `pipeline.py` is a thin adapter over the graph. **[R]**

### Grounding decision flow (the v2 honesty fix)
```mermaid
flowchart TD
  classDef actionNode fill:#0E7C66,stroke:#0A5C4C,stroke-width:2px,color:#FFFFFF;
  classDef decisionNode fill:#E67E22,stroke:#B9651A,stroke-width:2px,color:#FFFFFF;
  classDef altNode fill:#C0392B,stroke:#7B241C,stroke-width:2px,color:#FFFFFF;
  classDef termNode fill:#2C3E50,stroke:#1B2631,stroke-width:2px,color:#FFFFFF;
  U(["Upload"]):::termNode --> X["Extract text (pdfplumber)"]:::actionNode
  X --> G{"Content sufficient? length + résumé-likeness"}:::decisionNode
  G -->|"no"| H["HTTP 200 insufficient_content - 0 skills, 0 scores"]:::altNode
  G -->|"yes"| S["Detect skills with evidence + false-positive cleaning"]:::actionNode
  S --> R["Interpretable scores + explainability + LLM rationale (guarded)"]:::actionNode
```

### Component summary
- **Frontend** [V/R]: React 18, Vite (dev server, HMR), TailwindCSS, Recharts, React Flow (`reactflow`), Zustand (state), React Router v6, `framer-motion`, `react-dropzone`, `lucide-react`, `@react-oauth/google`.
- **Backend** [V/R]: FastAPI, uvicorn, SQLAlchemy 2.0 async, Alembic, pydantic 2.9.2, python-jose (JWT), passlib/bcrypt.
- **AI/ML** [V/R]: sentence-transformers 3.4.1 (`all-MiniLM-L6-v2`, local CPU, 384-dim), torch 2.3.1 CPU, spaCy 3.7 (`en_core_web_sm`), scikit-learn 1.4, langgraph 0.3.34, langchain-core 0.3.86; LLM factory over openai 1.109.1 / google-generativeai (Gemini) / anthropic.
- **Database** [V]: PostgreSQL 15. Tables seen created: `users, resumes, job_descriptions, analysis_results, talent_profiles, talent_scores, skills, skill_edges, workforce_batches`.
- **Auth** [V/R]: JWT (email/password); Google OAuth 2.0 optional.
- **Background jobs / queues** [?]: Redis present; whether it's used for real async jobs or only session/caching is **not confirmed**. No worker process was seen.
- **Storage** [V]: local filesystem `/app/uploads`; embedding cache + skill graph artifacts (`.npy` / `skill_graph.json`).
- **Deployment** [V]: Docker Compose (dev `docker-compose.yml`, prod `docker-compose.prod.yml`). Not deployed to any cloud.
- **External services** [V]: OpenAI (runtime rationales), Hugging Face (one-time MiniLM model download), optionally Google OAuth / Gemini.

---

## 5. Repository Structure (reconstructed — verify against actual tree)

> **[R]** unless marked. The v1 README and agent reports imply this shape; treat as expected, not confirmed.

```
TalentGraph AI/                 (local folder name has a space — cosmetic risk)
├── docker-compose.yml          [V]
├── docker-compose.prod.yml     [R]
├── Makefile                    [R]
├── .env / .env.example         [V] (.env present, gitignored)
├── README.md                   [R] (rewritten for TalentGraph)
├── build.md / build-v1.md      [V] (planning docs)
├── answer-this.md, BUILD_LOG.md, DECISIONS.md, CODEBASE_MAP.md   [R]
├── INTERVIEW_KIT.md, DEPLOY.md [R]
├── ANALYSIS_TRACE.md           [R — v2 Phase 0]
├── QA_REPORT.md                [?]
├── backend/
│   ├── Dockerfile              [V] (CPU torch step at line ~19)
│   ├── requirements.txt        [V]
│   ├── alembic/                [V] (versions/001_initial_schema.py [V])
│   ├── scripts/
│   │   ├── seed_data.py        [V]
│   │   ├── build_skill_graph.py            [R]
│   │   ├── gen_sample_resumes.py           [R]
│   │   ├── qa_test_grounding.py / qa_e2e.py [R — v2]
│   │   └── qa_inputs/ (blank/not_a_resume/sparse/strong)  [R — v2]
│   ├── app/
│   │   ├── main.py, config.py  [V]
│   │   ├── agents/ (base, parser, skill_analyzer, ats_evaluator,
│   │   │            career_prediction, feedback, pipeline, graph.py)  [R]
│   │   ├── talent/ (ontology/, adjacency.py, trajectory.py,
│   │   │            explain.py, fairness.py, llm.py)  [R]
│   │   ├── routers/ (auth, resume, analysis, job, admin, talent, workforce)  [R]
│   │   ├── models/, schemas/, services/, utils/  [R]
│   └── tests/                  [V — 57 tests reported]
└── frontend/
    ├── Dockerfile              [V]
    ├── package.json / package-lock.json  [V] (lock name still "smart-resume-…"? [?])
    ├── vite.config.js, tailwind.config.js [R]
    └── src/
        ├── main.jsx, App.jsx   [V]
        ├── components/Layout/ (Layout.jsx, Sidebar.jsx)  [V]
        ├── components/ (WhyPanel, EmptyState, Skeleton, Dropzone, StatCard…) [R]
        ├── pages/ (Login, Dashboard, AILab, Analysis, AdminDashboard,
        │           TalentGraph, CareerTrajectory, WorkforceDashboard)  [R]
        ├── api/ (axios clients), store/ (zustand)  [R]
```
**Likely missing / to confirm:** consumer-vs-operator separation (build-3), frontend tests, k8s manifests, CI workflows.

---

## 6. Existing Features

| Feature | Status | Quality | Dependencies | Blockers |
|---|---|---|---|---|
| Résumé upload + PDF parse | Working [V] | drag-drop was inconsistent/ugly; react-dropzone rebuild uncertain | pdfplumber | dropzone polish [?] |
| Skill extraction (grounded) | Working, fixed in v2 [R] | now evidence-based, false-positives cleaned | spaCy, ontology | needs Hari re-QA |
| **Grounding / honest empty state** | Fixed v2 [R] | blank/non-résumé → honest 200, 0 fabrication | content gate | verify in browser |
| Adjacent Skill Intelligence | Working [R] | documented learn-probability formula | embeddings, skill graph | — |
| Career Trajectory | Working, liked [V] | interpretable readiness + horizon heuristic | roles.json | — |
| Talent Graph viz (click-to-explain) | Working, liked [V] | 20-node graph, explainable panel | React Flow | — |
| Workforce Intelligence (batch) | Working, liked [V] | distribution, gaps, mobility w/ evidence | synthetic data | — |
| Score Radar / Key Impact Map | Working, liked [V] | good | Recharts | — |
| Explainability WhyPanel + fairness allowlist | Working [R] | grounded rationale + hallucination guard | LLM factory | — |
| LLM provider factory (openai/gemini/anthropic) | Working [V] | single switch, tested | openai key | key billing per call |
| ATS scoring / Résumé Health | Working, demoted [V] | now real component scores [R] | — | — |
| Recommended learning | Weak → partial fix [R] | generic courses replaced w/ labelled illustrative | ontology gaps | full skill-targeted reco uncertain |
| Agent pipeline visualization (AI Lab) | Broken/fake [V] | flashes "5 done" instantly | LangGraph log | real timings uncertain |
| AI Lab career-path | Broken [V] | not working | analysis API | fix uncertain |
| Admin analytics | Broken [V] | counts/avg don't update; score-distribution empty | analysis_results | fix uncertain |
| Auth (JWT + Google OAuth) | Working [V] | OAuth optional | python-jose | — |

---

## 7. Missing Features (priority order)

1. **[P0] Re-verify v2 grounding in the real browser** across every screen (agent had no headless browser; the framer-motion error proves visual/runtime is unverified). **[V]**
2. **[P0] Fix / confirm the broken v1 features** if v2 didn't: admin live counts + score distribution; AI Lab career-path; real agent-pipeline timings; polished dropzone. **[V/?]**
3. **[P1] Build-3 restructure**: collapse admin/employee → **consumer + single operator console** (usage, cost, LLM traces, trends, pipeline observability). **[V]**
4. **[P1] Skill-targeted learning resources** fully replacing any generic course content, tied to the résumé's actual gaps. **[V]**
5. **[P1] Full visual redesign** completion across all screens to the enterprise dark system (if v2 only did Phase 1). **[R]**
6. **[P2] create_all-vs-Alembic** reconciliation; **package-lock rename**; folder-name space cleanup. **[V]**
7. **[P2] Push to GitHub**; write release notes; tag a release. **[V]**
8. **[P3] Deployment** (Render + Vercel) per DEPLOY.md. **[V]**
9. **[P3] Frontend + E2E tests**; LLM-cost guardrails/observability. **[V]**
10. **[Nice] WebSocket live pipeline streaming; light theme; LangSmith.** **[?]**

---

## 8. Technical Debt

**Bugs (confirmed pattern of "passes build, fails at runtime")**
- Missing dependency in the running container (`framer-motion` import failed) — dev-server deps not installed after the agent added them. **[V]**
- v1 blank-page crash from an unimported icon — fixed, ESLint added. **[V]**
- Case-sensitivity folder bug (`ui/` vs `UI/`) that would break a clean clone — reported fixed. **[R]**
- Fabrication on empty input (v1) — reported fixed in v2, **needs Hari's own re-QA**. **[R]**

**Shortcuts / architecture smells**
- **Two schema sources of truth**: app `create_all` on startup *and* Alembic migrations — they collided (`relation "users" already exists`); worked around with `alembic stamp head`. Must reconcile to Alembic-only. **[V]**
- Skill/role ontology is **LLM-curated illustrative data**, not real ESCO/O*NET (honestly labelled, but a reviewer should know). **[R]**
- Horizon estimates + learn-probability are **documented heuristics**, not trained models (labelled). **[R]**
- Admin/employee role model is **multi-tenancy cosplay** without real tenants — flagged for removal. **[V]**

**Scalability / performance**
- Synchronous analysis over HTTP; no confirmed job queue despite Redis being present. Batch of 50 résumés may block. **[?]**
- MiniLM runs in-process on CPU; fine for demo, not for scale. **[V]**

**Security**
- `.env` gitignored and key kept out of git — good. **[V]**
- OAuth/JWT present but not audited; no rate limiting confirmed (slowapi is on the v1 roadmap, unbuilt). **[?]**
- OpenAI billed per call with **no confirmed cost guardrail** — an operator concern. **[V]**

**Trust debt (most important for this project's purpose)**
- The recurring risk is the AI agent **reporting success it hasn't verified**. The mitigation already adopted — adversarial fixtures + live-API checks + real browser QA — must remain mandatory.

---

## 9. Documentation Status

| Document | Status |
|---|---|
| README | Exists, rewritten for TalentGraph [R] |
| Architecture doc | Partial (in build.md / this recovery doc); no standalone [?] |
| Setup / Run guide | In README + this conversation; accurate for Docker [V] |
| API docs | FastAPI auto `/docs` (Swagger) live [V] |
| Deployment guide | DEPLOY.md (Render+Vercel) [R] |
| Developer guide | CODEBASE_MAP.md [R] |
| Environment variables | .env.example documents LLM_PROVIDER/OPENAI_*/DB/REDIS [V] |
| Contributing guide | In original README [R] |
| Testing guide | Not standalone; qa scripts exist [R] |
| Release notes | **Missing** [V] |
| BUILD_LOG / DECISIONS / answer-this | Exist, maintained by agent [R] |
| ANALYSIS_TRACE / QA_REPORT | v2 artifacts [R/?] |

**Missing documentation:** consolidated Architecture doc, Release Notes, Testing guide, an accurate "current state" doc (this one), and an operator/runbook once build-3 lands.

---

## 10. Testing Status

- **Unit (backend):** ~**57 tests** reported passing (baseline was 0/13; grew 47→49→57). Cover auth, resume, agents, adjacency, trajectory, explain, fairness, workforce, LLM factory (openai mock + no-key fallback). **[R]**
- **Integration / adversarial:** `qa_test_grounding.py` + `qa_e2e.py` over the **live HTTP API** on 4 fixtures (blank / not-a-résumé / sparse / strong) — the key v2 verification. **[R]**
- **E2E browser:** **none.** No headless browser in the build env; this is the gap that let the framer-motion runtime error through. **[V]**
- **Frontend unit tests:** **none** confirmed; ESLint `no-undef` added as a guard. **[V]**
- **Manual:** Hari's v1 QA (found fabrication, broken admin, fake pipeline, generic courses, weak dashboard); v2 manual QA **pending**. **[V]**
- **Coverage gaps / critical scenarios to test:** blank/garbage upload; non-PDF; huge PDF; concurrent uploads; admin counts after new analysis; workforce batch of many résumés; OpenAI key missing/over-quota fallback; a clean clone on a case-sensitive filesystem; the full click-through of every page with the console open.

---

## 11. Deployment Readiness

**Can it deploy today? No.** It **runs locally** on Docker Compose, but is not deployable as-is.

Blockers:
1. **Not pushed to GitHub** — all commits are local. **[V]**
2. **v2 not visually verified** — a runtime import error was live at pause; unknown how many screens actually render. **[V]**
3. **Schema source-of-truth conflict** (create_all vs Alembic) makes a clean-DB migration fragile. **[V]**
4. **No cloud accounts / secrets set** (Render, Vercel, OpenAI prod key) — human-only steps, not done. **[V]**
5. **No cost guardrail** on the per-call OpenAI usage for a public deployment. **[V]**
6. **Frontend prod build not verified** end-to-end (only `npm run build` compile, which historically missed runtime bugs). **[V]**
7. Local folder name has a space; ensure deploy paths/scripts handle it. **[V]**

---

## 12. Unknowns (no guessing)

- Which **v2 phases actually completed** beyond Phase 0/1/2 (grounding + design foundation). Phases 3,5,6,7,8,9,10 status is **unconfirmed**. **[?]**
- Whether **admin analytics** (live counts + score distribution) and **AI Lab career-path** were fixed in v2. **[?]**
- Whether the **agent pipeline** now shows real timings or still the fake instant animation. **[?]**
- Whether **create_all-vs-Alembic** was reconciled and **package-lock** renamed. **[?]**
- Whether **Redis** is used for real background jobs/queues or only caching/sessions. **[?]**
- The **exact current git HEAD**, full commit list, and whether the working tree is clean. Reported "8 clean commits 37f480d→81ec146" for v2, but unverified. **[?]**
- **Exact file tree** — reconstructed, not inspected. **[?]**
- Whether the **framer-motion runtime error** is fully resolved after the rebuild/`npm install`. **[?]**
- Real **test coverage %** and whether all 57 pass right now on this machine. **[?]**
- Whether the **honest empty-state UI** actually renders correctly (only the API behavior was verified). **[?]**

**First recovery action must be to resolve these by inspection, not assumption.**

---

## 13. Recovery Plan (phased)

### Phase 1 — Recover context (inspect, don't trust)
- Read this doc + `build.md`, `build-v1.md`, `BUILD_LOG.md`, `DECISIONS.md`, `answer-this.md`, `ANALYSIS_TRACE.md`, `QA_REPORT.md`.
- `git log --oneline`, `git status`, `git diff` — establish the true current state.
- Bring the stack up; resolve the framer-motion dep; **open every page in a browser with the console open** and record what actually renders vs breaks (produce `STATE_OF_TRUTH.md`).
- Run the backend suite + the adversarial QA harness; record real pass/fail.

### Phase 2 — Complete missing features
- Close whatever v2 phases are actually unfinished (dropzone, dashboard redesign, skill-targeted reco, real pipeline timings, admin live analytics, AI Lab career-path).
- Execute **build-3**: collapse admin/employee into **consumer + operator console** (see §14 for the decision and the recommended shape).

### Phase 3 — Testing
- Add frontend tests + a real E2E browser pass (Playwright) covering the adversarial inputs and every route.
- Keep the adversarial harness as a required gate.

### Phase 4 — Bug fixes
- Fix everything surfaced in Phase 1's `STATE_OF_TRUTH.md`; reconcile create_all/Alembic; clean the folder-name/case issues.

### Phase 5 — Documentation
- Consolidated Architecture doc, Release Notes, Testing guide, operator runbook, refreshed README with real screenshots + honest methodology.

### Phase 6 — Deployment
- Verify prod build; set up Render + Vercel (human does accounts/secrets); add an OpenAI cost guardrail; deploy; smoke-test the adversarial inputs against the live URL.

### Phase 7 — GitHub release
- Push; write release notes; tag `v1.0.0`; ensure a clean clone builds and runs from scratch on a case-sensitive filesystem.

```mermaid
gantt
  title Recovery roadmap
  dateFormat X
  axisFormat %s
  section Recover
  Inspect + state-of-truth      :a1, 0, 1
  section Build
  Finish v2 gaps                :a2, 1, 2
  Build-3 consumer/operator     :a3, 2, 3
  section Harden
  Tests + E2E                   :a4, 3, 4
  Bug fixes                     :a5, 4, 5
  section Ship
  Docs                          :a6, 5, 6
  Deploy                        :a7, 6, 7
  GitHub release                :a8, 7, 8
```

---

## 14. Claude Code Handoff (paste-ready)

> Note: my (Claude's) opinion on the pending decision, since Hari asked me to give it: **collapse admin/employee into two surfaces, not two roles.** A public consumer app (any user uploads their own résumé) + a single operator console for Hari (usage, cost, LLM traces, score trends, pipeline observability). But **do not delete Workforce Intelligence** — repurpose it as an *operator* batch capability, not an employee role. The employee login/org multi-tenancy is cosplay; the operator observability angle is genuinely impressive for an Eightfold interview. This is baked into the handoff below.

---

```
You are resuming TalentGraph AI after a long gap. Do NOT trust prior "it's done" reports —
this project has a documented history of the build agent reporting success while the app
crashed at runtime or fabricated data. Verify everything by inspection and by running it.

PROJECT OVERVIEW
TalentGraph AI is an explainable talent-intelligence web app (transformed from a résumé
analyzer) built as an interview/portfolio project aligned with Eightfold AI. A user uploads
a résumé; the app extracts a GROUNDED skill profile, builds an embedding-based skill graph,
surfaces adjacent skills, predicts career trajectories, and attaches a transparent "why"
decomposition to every score. A batch mode does workforce-level aggregation. Analysis runs
as a LangGraph multi-agent pipeline. The defining principle: NOTHING the app shows may be
fabricated — grounded/interpretable values or clearly-labelled illustrative data only.

ARCHITECTURE
- Frontend: React 18, Vite, Tailwind, Recharts, React Flow, Zustand, React Router v6,
  framer-motion, react-dropzone, lucide-react. Port 5173.
- Backend: FastAPI, SQLAlchemy 2.0 async, Alembic, pydantic 2.9.2, JWT + optional Google OAuth.
  Port 8000.
- AI/ML: sentence-transformers all-MiniLM-L6-v2 (local CPU), spaCy en_core_web_sm, sklearn,
  langgraph + langchain-core; LLM factory over openai (gpt-4o-mini, current) | gemini | anthropic,
  selected by LLM_PROVIDER. Grounded rationale has a hallucination guard + fallback.
- Data: PostgreSQL 15 (host 5434 -> container 5432), Redis 7 (host 6381 -> container 6379).
  Tables: users, resumes, job_descriptions, analysis_results, talent_profiles, talent_scores,
  skills, skill_edges, workforce_batches. Ontology: 712 skills, ~2819 skill-graph edges,
  20 synthetic résumés, 1 demo workforce batch. Storage: /app/uploads.
- Deploy: Docker Compose (dev + prod). Runs locally; NOT deployed; NOTHING pushed to GitHub.
- Seed logins: admin@talentgraph.ai/Admin123!, alice@example.com/TestUser1! (+bob/carol).

CURRENT STATE (verify, don't assume)
- v1 platform runs on a full local Docker stack; seed works.
- OpenAI provider wired and confirmed with one live grounded rationale.
- v2 reportedly fixed the #1 bug: blank/non-résumé now returns an honest 200 "insufficient_content"
  with zero skills/scores (verified over the API, NOT in the browser).
- A live runtime error (framer-motion import) existed at pause; dev-server deps may be missing.
- UNKNOWN / UNVERIFIED: how many v2 UI phases actually landed; whether admin live analytics +
  score distribution, AI Lab career-path, and REAL agent-pipeline timings were fixed; whether
  create_all-vs-Alembic was reconciled and package-lock renamed; the true git state.

REMAINING TASKS (priority order)
P0  Resolve framer-motion dep; bring up the stack; open EVERY page in a real browser with the
    console open; write STATE_OF_TRUTH.md listing what actually renders vs breaks. Run the backend
    suite and the adversarial QA harness (qa_inputs: blank / not_a_resume / sparse / strong) and
    record real results.
P0  Confirm the grounding/honesty behavior in the BROWSER (not just the API), including the
    insufficient-content panel.
P1  Fix any still-broken features: admin live counts + score-distribution, AI Lab career-path,
    real per-agent pipeline timings (no fake instant "5 done"), polished react-dropzone.
P1  BUILD-3 RESTRUCTURE: remove the admin/employee role split. Deliver two surfaces:
    (a) CONSUMER app — any user uploads their own résumé, gets grounded talent analysis;
    (b) OPERATOR console (single operator) — usage, cost-per-analysis, LLM traces/observability,
    score trends, pipeline health. Repurpose Workforce Intelligence as an OPERATOR batch capability,
    do NOT delete it. Rip out employee accounts + fake org/multi-tenancy scaffolding.
P1  Skill-targeted learning resources tied to the résumé's real gaps (no generic resume-writing/ATS).
P2  Reconcile create_all -> Alembic single source of truth; rename package-lock project to
    talentgraph-ai-frontend; fix any case-sensitivity/folder-space issues for clean clones.
P2  Add frontend + Playwright E2E tests covering the adversarial inputs and every route.
P2  Add an OpenAI cost guardrail for the operator/deployment.
P3  Refresh README (real screenshots, honest methodology), write Architecture doc, Testing guide,
    Release Notes, operator runbook. Then push to GitHub and tag v1.0.0. (Human does account
    creation, secrets, git push, and any cloud deploy — never do those yourself.)

CODING STANDARDS
- Match the existing stack and conventions; do not rewrite working modules to rewrite them.
- Enterprise dark design system already defined in build.md §2 (tokens, Inter + tabular mono,
  shared component kit, subtle framer-motion). Reuse it; keep it consistent.
- Every score/output carries the explainability contract (value, contributors with evidence,
  method, grounded rationale, provenance). LLM rationale must reference only real contributors
  (keep the hallucination guard).
- No blank panels: every data view has loading (skeleton), empty (designed EmptyState), and error states.

CONSTRAINTS
- Never fabricate data; grounded or clearly-labelled illustrative only.
- Never invent secrets; read from env; placeholders only in .env.example. Never git push, deploy,
  create accounts, spend money, or delete data — write exact human steps into answer-this.md instead.
- Commit locally per phase with conventional messages. Keep BUILD_LOG.md, DECISIONS.md, answer-this.md
  current. A blocker halts one thread, not the build — continue on independent work.
- DO NOT REGRESS the features Hari likes: Talent Graph (click-to-explain), Career Trajectory,
  Workforce Intelligence (distribution/gaps/mobility with evidence drill-down), Score Radar,
  Key Impact Map. Re-verify each after any change.

EXPECTED OUTPUTS
- STATE_OF_TRUTH.md (real, browser-verified current state).
- Fixed/completed features per the task list, each verified in the running app.
- Build-3 consumer/operator restructure.
- Passing backend suite + adversarial harness + a real E2E pass.
- Updated docs; a clean-clone-buildable repo ready for the human to push.

ACCEPTANCE CRITERIA
- A clean clone with only GEMINI_API_KEY or OPENAI_API_KEY set builds and runs via docker compose.
- Blank/non-résumé uploads return the honest insufficient-content state IN THE BROWSER — zero
  fabrication anywhere.
- Sparse and strong résumés return correct, grounded, evidence-backed analyses.
- Admin/operator analytics update live after a new analysis; no empty/blank panels anywhere.
- Agent pipeline shows real per-agent timings; recommendations are skill-targeted; AI confidence
  is defined with a tooltip (or removed).
- All protected features still work. Every route verified in a real browser with a clean console.
- Nothing pushed/deployed by the agent; all human-only steps documented in answer-this.md.

Start with P0 (recover the truth). Do not write feature code until STATE_OF_TRUTH.md exists.
```
