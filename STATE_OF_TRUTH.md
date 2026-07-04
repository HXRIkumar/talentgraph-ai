# STATE_OF_TRUTH.md — TalentGraph AI (recovery Phase 0)

**Verified:** 2026-06-28, by running the real stack + Playwright headless browser + backend suite + adversarial harness.
**Confidence:** [V] = I saw it happen (real logs / real browser screenshot). [R] = reported, not re-verified. [?] = unknown.

> Supersedes optimistic prior "done" claims. Everything below marked [V] was observed this session.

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

## Confirmed BROKEN (with visual proof) [V]
1. **Admin KPIs** — "Total Applications: 0" and "Avg Score: 0" cards, despite "Applications Over Time" showing ~22 and "Top Missing Sections" populated. Root cause: the backend `admin_service.get_analytics()` returns correct numbers (`total_applications`, `avg_resume_score`); the **frontend reads mismatched field names** → renders 0. (R1 fix.)
2. **Admin "Score Distribution"** — empty dashed panel. Same field-contract mismatch (`score_distribution` dict vs whatever the chart reads). (R1 fix.)

## Not yet re-verified this session [R/?]
- **AI Lab** career-path + **real per-agent pipeline timings** (recovery says fake instant "5 done") — route renders [V] but the timing/career-path correctness is **not yet inspected** [?].
- **react-dropzone polish** — dropzone works (upload succeeded in browser [V]); "polish" is subjective/uninspected [?].
- **Skill-targeted learning** — Dashboard shows labelled illustrative learning [R]; not yet tied to real résumé gaps [?].
- **Dashboard latest-analysis panel** for a user who has an analysis — the admin's own dashboard showed the empty state; needs confirmation whether that's correct (no analysis for that view) or a fetch bug [?].

## Not started [V]
- Build-3 (consumer/operator restructure) — admin/employee split still present.
- create_all → Alembic reconciliation; package-lock already renamed to `talentgraph-ai-frontend` [V, done in v2].
- Deployment / GitHub push of recovery work.

## Protected features (must not regress) — status
Talent Graph (click-to-explain) [V rendered], Career Trajectory [V route], Workforce [V route], Score Radar / Key Impact Map [on Analysis page, /analysis/:id rendered V]. Endpoints re-verified over API this session (adjacency 8+explainability, trajectory Backend→Senior, workforce 20/6-mobility/evidence).

## Recovery priority (updated from verified state)
- **R1 (now):** fix admin analytics field-contract mismatch (KPIs + score distribution) → live, no blank panels.
- **R1:** inspect AI Lab pipeline timings/career-path; fix if fake.
- **R1/R2:** skill-targeted learning; build-3 consumer/operator restructure (large).
- **R3:** alembic reconcile, E2E test files committed, docs, release-readiness. Human-only: git push, deploy.
