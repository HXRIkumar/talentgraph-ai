# STATE_OF_TRUTH.md — TalentGraph AI (recovery Phase 0)

**Verified:** 2026-06-28, by running the real stack + Playwright headless browser + backend suite + adversarial harness.
**Confidence:** [V] = I saw it happen (real logs / real browser screenshot). [R] = reported, not re-verified. [?] = unknown.

> Supersedes optimistic prior "done" claims. Everything below marked [V] was observed this session.

> **Superseded in part (overnight pass, 2026-08-28).** This document is a
> snapshot of 2026-06-28 and is not maintained. Two things it did not catch:
> the Score Radar was still computing its axes as arithmetic on unrelated
> scores, and the AI Lab was still animating a fabricated pipeline. Both are
> fixed, and the class is now blocked in CI by
> `backend/scripts/qa_provenance.py`. The suite is 113 backend tests and 24
> frontend component tests, not the 57 quoted below. See `NIGHT_PROGRESS.md`
> for what the overnight pass changed and what it could not verify.

## Stack — RUNNING [V]
`docker compose ps`: backend :8000 (healthy, `db_connected:true`), frontend :5173, postgres :5434, redis :6381 — all up. Seed users exist (`admin@talentgraph.ai/Admin123!`). Git HEAD `3365fd4`; working tree had only `skill_graph.json` (seed-regenerated) + the recovery docs untracked.

## The feared framer-motion runtime crash — RESOLVED [V]
The frontend **container** now has `framer-motion` in its `node_modules`. Every route was rendered headless with the console captured — **no Vite error overlay, no uncaught pageerror, no blank screen** on any route.

## Every route renders — VERIFIED IN BROWSER [V]
`scripts/qa_browser.py` (Playwright, seeds auth in localStorage, screenshots each):

| Route | Result |
|---|---|
| /login | OK (1 benign 403 probe in console) |
| /dashboard | OK — dark theme, dropzone, Talent-Intelligence cards, honest "No skill data yet" empty state |
| /talent-graph | OK — React Flow graph, present(green)/adjacent(orange) nodes, legend, click-to-explain panel, honest provenance footer |
| /career | OK |
| /workforce | OK |
| /lab (AI Lab) | OK (renders; see broken-features note) |
| /admin | OK (renders; analytics partially broken — below) |
| /analysis/:id | OK (real analysis rendered) |

## Grounding / honesty — VERIFIED IN BROWSER [V]
`scripts/qa_grounding_browser.py` uploads through the real dropzone:
- **Blank PDF** → amber panel "We couldn't analyze this file — No readable text found", **zero skills, zero scores, no fabricated sections**. Screenshot captured.
- **Strong résumé** → navigates to /analysis/:id, real grounded content renders.
- Live-API adversarial harness (`qa_e2e.py`) on all 4 fixtures: blank/recipe → `insufficient_content` 0/0; sparse → Python+SQL; strong → 23 grounded skills. [V]

## Tests [V]
`pytest` → **57 passed**. Adversarial grounding harness green. No frontend unit/E2E tests existed before this session (added Playwright route + grounding harnesses now).

## Was BROKEN → NOW FIXED (verified in browser this session) [V]
1. **Admin KPIs** — root cause was a frontend/backend field-name mismatch (frontend read `total_analyses`/`average_resume_score`/`score_histogram`; API returns `total_applications`/`avg_resume_score`/`score_distribution`). **Fixed** → verified in browser: Total Applications **31**, Avg Score **38**, counts update live after new analyses. (commit `4b6d754`)
2. **Admin Score Distribution** — was empty; the `score_distribution` dict wasn't transformed to the chart array. **Fixed** → verified: populated histogram. (commit `4b6d754`)
3. **AI Lab fabrication** — was a fake `setInterval` step animation + hardcoded decision metrics (35/25/20/10/10). **Fixed** → real per-agent timings from `agent_pipeline_log` (Parser 10ms, Skill Analyzer 14ms, …) + real ATS `component_scores` (Skills 88%, Experience 90%, Formatting 73%). Verified in browser. (commit `1615111`)

## Not yet re-verified this session [R/?]
- **AI Lab** career-path + **real per-agent pipeline timings** (recovery says fake instant "5 done") — route renders [V] but the timing/career-path correctness is **not yet inspected** [?].
- **react-dropzone polish** — dropzone works (upload succeeded in browser [V]); "polish" is subjective/uninspected [?].
- **Skill-targeted learning** — Dashboard shows labelled illustrative learning [R]; not yet tied to real résumé gaps [?].
- **Dashboard latest-analysis panel** for a user who has an analysis — the admin's own dashboard showed the empty state; needs confirmation whether that's correct (no analysis for that view) or a fetch bug [?].

## Build-3 (consumer/operator restructure) — DONE + verified [V]
- No employee/org/tenant/multi-tenancy scaffolding existed to remove (role model is just `user | admin`) — verified by grep.
- Reframed the admin surface as a single **Operator Console**: nav "Admin"→"Operator", title "Operator Console".
- Added **Operator Observability** (real data): LLM provider/model/mode, cost estimate (labelled; $0 under TESTING), pipeline health (success rate + avg ms) and a per-agent timings table — new `GET /admin/operator-metrics`. Verified in browser (screenshot). Consumer surface = any user (unchanged); Workforce preserved as an operator/analyst batch capability.

## create_all → Alembic — RECONCILED + verified [V]
- Fixed a real migration crash (001 created 3 indexes twice → `alembic upgrade head` failed on a fresh DB; create_all had masked it). Verified: fresh DB `alembic upgrade head` → all 9 tables.
- Compose now runs `alembic upgrade head` then uvicorn; removed `create_all` from the app. **Alembic is the single schema source.** Backend healthy after recreate; 57 tests pass; all routes render. → "clean clone builds+runs via docker compose" now holds through migrations.

## Remaining work (honest — NOT done) [V]
- **AI Lab timings for the new talent nodes** show "–" (they don't emit `execution_ms`); honest, could be instrumented. Career-prediction confidence is a real (low) legacy overlap score.
- **Deeper LLM per-request tracing** and a **hard OpenAI cost guardrail** (a spend cap) — observability is delivered; an enforcing cap is a future enhancement.
- **react-dropzone** visual polish — functions correctly (verified); not restyled.
- **Deployment / GitHub push** of recovery work — human-only (see answer-this.md).

## Protected features (must not regress) — status
Talent Graph (click-to-explain) [V rendered], Career Trajectory [V route], Workforce [V route], Score Radar / Key Impact Map [on Analysis page, /analysis/:id rendered V]. Endpoints re-verified over API this session (adjacency 8+explainability, trajectory Backend→Senior, workforce 20/6-mobility/evidence).

## Recovery priority (updated from verified state)
- **R1 (now):** fix admin analytics field-contract mismatch (KPIs + score distribution) → live, no blank panels.
- **R1:** inspect AI Lab pipeline timings/career-path; fix if fake.
- **R1/R2:** skill-targeted learning; build-3 consumer/operator restructure (large).
- **R3:** alembic reconcile, E2E test files committed, docs, release-readiness. Human-only: git push, deploy.
