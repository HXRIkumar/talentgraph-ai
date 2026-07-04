# Release Notes — TalentGraph AI

## v1.0.0 (pending human `git push` + tag)

An explainable talent-intelligence platform: upload a résumé → grounded skill profile, embedding-based skill graph, adjacent skills, career trajectories, and a transparent "why" behind every score. Multi-agent (LangGraph) pipeline. Consumer app + single operator console.

### Highlights
- **Grounded & honest by design.** Blank / non-résumé uploads return an honest `insufficient_content` state — zero skills, zero scores — instead of fabricating. Every extracted skill is provably present in the résumé text. Verified end-to-end in the browser and via an adversarial harness (blank / not_a_resume / sparse / strong).
- **Adjacent Skill Intelligence** — MiniLM cosine skill graph; documented `learn_probability`.
- **Career Trajectory** — interpretable readiness + labelled horizon heuristic.
- **Per-score explainability** — value, weighted contributors with evidence, method, grounded rationale (LLM guarded against inventing factors), provenance.
- **Talent Graph** (React Flow, click-to-explain), **Workforce Intelligence** (distribution / gaps / internal-mobility with evidence), **Score Radar**, **Key Impact Map**.
- **Operator Console** — usage, an honest cost estimate, LLM config, and pipeline health with **real per-agent timings** from the audit log.
- **Multi-agent pipeline** (LangGraph) wrapping the original deterministic agents as tools.
- **LLM provider factory** — openai (gpt-4o-mini) / gemini / anthropic via `LLM_PROVIDER`; deterministic mock under `TESTING=1`.

### Fixed in the recovery pass
- Resolved the `framer-motion` runtime import failure (all routes render — verified headless).
- Admin/operator analytics no longer read stale field names → live KPIs + populated score distribution.
- AI Lab de-fabricated: real per-agent timings + real component metrics (was a fake animation + hardcoded numbers).
- **Alembic is now the single schema source** — fixed a duplicate-index migration crash that broke a clean-clone `alembic upgrade head`; compose migrates then serves.
- Case-sensitivity import fix (`EmptyState` under `UI/`); package-lock renamed `talentgraph-ai-frontend`; CPU-only torch; Docker host-port remaps (pg 5434, redis 6381).

### Data & methodology (honest)
Real/computed: MiniLM embeddings, cosine skill graph, interpretable scores, evidence-grounded extraction. Illustrative/labelled: the 712-skill / 82-role ontology (ESCO/O*NET-inspired, not proprietary-trained), horizon heuristic, 20 synthetic demo résumés. No fabricated data, no fake metrics.

### Known limitations
- New talent graph-nodes report "–" for per-agent timing (not instrumented).
- LLM cost is an estimate + observability, not an enforced spend cap.
- Not deployed; recovery commits are local until the human pushes.

### Run locally
`cp .env.example .env` → `docker compose up --build` → `make seed`. App at http://localhost:5173 (admin@talentgraph.ai / Admin123!). See README.md.

### Verification
57 backend tests pass; adversarial grounding harness green; Playwright headless renders all 8 routes clean; grounding + admin + AI Lab + operator console verified in the browser (screenshots).
