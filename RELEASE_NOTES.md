# Release Notes — TalentGraph AI

## v1.0.0 (pending human `git push` + tag)

An explainable talent-intelligence platform: upload a résumé → grounded skill profile, embedding-based skill graph, adjacent skills, career trajectories, and a transparent "why" behind every score. Multi-agent (LangGraph) pipeline. Consumer app + single operator console.

### Highlights
- **Grounded & honest by design.** Blank / non-résumé / keyword-stuffed uploads return an honest `insufficient_content` state — zero skills, zero scores — instead of fabricating. Every extracted skill is provably present in the résumé text. Verified end-to-end in the browser and via an adversarial harness (blank / not_a_resume / keyword_stuffed / sparse / strong).
- **The honesty claim is enforced, not asserted.** `backend/scripts/qa_provenance.py` is a required CI job that fails the build when a UI surface renders a number with no traceable source in the API payload, or when the API serves a measurement nothing measured. It exists because the claim was, for a while, false — see below.
- **Adjacent Skill Intelligence** — MiniLM cosine skill graph; documented `learn_probability`.
- **Career Trajectory** — interpretable readiness + labelled horizon heuristic.
- **Per-score explainability** — value, weighted contributors with evidence, method, grounded rationale (LLM guarded against inventing factors), provenance.
- **Talent Graph** (React Flow, click-to-explain), **Workforce Intelligence** (distribution / gaps / internal-mobility with evidence), **Score Radar**, **Key Impact Map**.
- **Operator Console** — usage, an honest cost estimate, LLM config, and pipeline health with **real per-agent timings** from the audit log (only the agents that record one; the hand-built LangGraph node entries carry no time and are counted as absent, not as zero).
- **Multi-agent pipeline** (LangGraph) wrapping the original deterministic agents as tools.
- **LLM provider factory** — openai (gpt-4o-mini) / gemini / anthropic via `LLM_PROVIDER`; deterministic mock under `TESTING=1`.
- **Operator numbers say what they are.** `conversion_rate` is counted (share of registered users with at least one completed analysis) and ships with its own definition. The LLM cost is flagged `is_estimate`, badged **Estimate** in the console, and states its assumption: a configured per-analysis rate, not measured token usage. `avg_pipeline_ms` is the pipeline's own perf_counter measurement, persisted per analysis (`003`), and ships with `timed_analyses` saying how many runs the average covers; it is `null`, never `0`, when nothing has been timed. It used to be the sum of the per-agent times divided by the run count — a figure that read 68 ms against an actual 91.4.

### Fixed in the recovery pass
- Resolved the `framer-motion` runtime import failure (all routes render — verified headless).
- Admin/operator analytics no longer read stale field names → live KPIs + populated score distribution.
- AI Lab decision metrics de-fabricated: real ATS component scores replaced the hardcoded 35/25/20/10/10.
- **Alembic is now the single schema source** — fixed a duplicate-index migration crash that broke a clean-clone `alembic upgrade head`; compose migrates then serves.
- Case-sensitivity import fix (`EmptyState` under `UI/`); package-lock renamed `talentgraph-ai-frontend`; CPU-only torch; Docker host-port remaps (pg 5434, redis 6381).

### Fixed in the overnight pass (2026-08-28)
The two panels the recovery pass believed it had fixed, and had not:
- **Score Radar** now reads the real ATS `component_scores` and renders an explicit empty state when they are absent. It previously computed its axes as arithmetic on two unrelated scores (`resume_score + 5`, `ats_score - 5`, `resume_score - 10`) with fallbacks of 50/45/40/55/60, including an "Education" axis with no source at all.
- **AI Lab pipeline** no longer runs a `setInterval` that marches five hardcoded labels across the screen and marks agents "Completed" that have reported nothing. While a run is in flight the UI says so and claims no per-step completion; the real per-agent timings appear when the audit log does.
Also: the operator console's `conversion_rate` is counted instead of returned as a literal 30.0, and the LLM cost estimate is labelled as an estimate in both the payload and the UI; refresh tokens can no longer authenticate as access tokens; one `SECRET_KEY` source with a production startup guard; PDF uploads validated by signature with explicit 413/415; per-IP rate limits on login and upload; the five per-component score columns are persisted from real data instead of two no-op loops writing zeros; React error boundaries; integration tests through the real HTTP stack against a real database; and frontend component tests.

### Data & methodology (honest)
Real/computed: MiniLM embeddings, cosine skill graph, interpretable scores, evidence-grounded extraction, platform analytics. Illustrative/labelled: the 712-skill / 82-role ontology (ESCO/O*NET-inspired, not proprietary-trained), horizon heuristic, 20 synthetic demo résumés, the LLM cost estimate. Every number is one or the other, and the labelled ones say so where they are rendered.

### Known limitations
- New talent graph-nodes report "—" for per-agent timing (not instrumented).
- LLM cost is an estimate + observability, not an enforced spend cap.
- Not deployed; commits are local until the human pushes.

### Run locally
`cp .env.example .env` → `docker compose up --build` → `make seed`. App at http://localhost:5173 (admin@talentgraph.ai / Admin123!). See README.md.

### Verification
113 backend tests and 24 frontend component tests pass; the adversarial grounding harness and the provenance gate are green; Playwright headless renders all 8 routes clean; grounding + admin + AI Lab + operator console verified in the browser (screenshots).

The browser verification above dates from the recovery pass. The overnight pass had no Docker daemon available, so its changes were verified by the test suites, the provenance gate, `npm run build` and static parsing of the compose and CI files — not against a running stack. Anything that needs Postgres or a live container is called out in `NIGHT_PROGRESS.md`.
