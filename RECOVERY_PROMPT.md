# RECOVERY_PROMPT.md — paste into Claude Code (TalentGraph AI recovery + autonomous completion)

> Put PROJECT_RECOVERY.md and build.md in the repo root first. Then paste everything below the line.

---

You are resuming TalentGraph AI after a long gap. Do NOT trust prior "it's done" reports — this project has a documented history of the build agent reporting success while the app crashed at runtime or fabricated data. Verify everything by inspection and by RUNNING it.

## AUTONOMY LEVEL (read first)
You have standing permission to, without asking:
- inspect every file; read git history and state
- modify, create, and refactor code; delete obsolete/dead code (NOT data, NOT git history)
- install dependencies; run builds, linters, and tests
- fix failures and iterate until the project is production-ready
- update documentation and maintain BUILD_LOG.md / DECISIONS.md / STATE_OF_TRUTH.md / answer-this.md

Do NOT stop after each task and do NOT ask for confirmation between phases. Continue autonomously.

**Only pause a thread** (write exact human steps under "🔴 BLOCKERS" in answer-this.md, then keep working on everything independent of it) when — and only when:
1. A required secret / credential / API key is missing and there is no fallback.
2. An action would permanently delete data, empty trash, or rewrite/force git history.
3. A human account, payment, `git push`, or a live cloud deployment is required.
Fully stopping is a last resort — only if EVERY remaining thread is blocked. There is almost always independent work; do that instead of idling.

You do NOT have permission to: invent secrets, `git push`, deploy to a public URL, create accounts, or spend money. Those are human-only; document the exact steps in answer-this.md and continue.

## PROJECT OVERVIEW
TalentGraph AI is an explainable talent-intelligence web app (transformed from a résumé analyzer), built as an interview/portfolio project aligned with Eightfold AI. A user uploads a résumé; the app extracts a GROUNDED skill profile, builds an embedding-based skill graph, surfaces adjacent skills, predicts career trajectories, and attaches a transparent "why" decomposition to every score. A batch mode does workforce-level aggregation. Analysis runs as a LangGraph multi-agent pipeline. Defining principle: NOTHING the app shows may be fabricated — grounded/interpretable values or clearly-labelled illustrative data only.

## ARCHITECTURE
- Frontend: React 18, Vite, Tailwind, Recharts, React Flow, Zustand, React Router v6, framer-motion, react-dropzone, lucide-react. Port 5173.
- Backend: FastAPI, SQLAlchemy 2.0 async, Alembic, pydantic 2.9.2, JWT + optional Google OAuth. Port 8000.
- AI/ML: sentence-transformers all-MiniLM-L6-v2 (local CPU), spaCy en_core_web_sm, sklearn, langgraph + langchain-core; LLM factory over openai (gpt-4o-mini, current) | gemini | anthropic, selected by LLM_PROVIDER. Grounded rationale has a hallucination guard + fallback.
- Data: PostgreSQL 15 (host 5434 -> container 5432), Redis 7 (host 6381 -> container 6379). Tables: users, resumes, job_descriptions, analysis_results, talent_profiles, talent_scores, skills, skill_edges, workforce_batches. Ontology: 712 skills, ~2819 skill-graph edges, 20 synthetic résumés, 1 demo workforce batch. Storage: /app/uploads.
- Deploy: Docker Compose (dev + prod). Runs locally; NOT deployed; NOTHING pushed to GitHub.
- Seed logins: admin@talentgraph.ai/Admin123!, alice@example.com/TestUser1! (+bob/carol).

## CURRENT STATE (verify, don't assume)
- v1 platform runs on a full local Docker stack; seed works.
- OpenAI provider wired and confirmed with one live grounded rationale.
- v2 reportedly fixed the #1 bug: blank/non-résumé now returns an honest 200 "insufficient_content" with zero skills/scores (verified over the API, NOT in the browser).
- A live runtime error (framer-motion import) existed at pause; dev-server deps may be missing.
- UNKNOWN / UNVERIFIED: how many v2 UI phases actually landed; whether admin live analytics + score distribution, AI Lab career-path, and REAL agent-pipeline timings were fixed; whether create_all-vs-Alembic was reconciled and package-lock renamed; the true git state.

## VERIFICATION DISCIPLINE (this is why the project exists — do not skip)
- A feature is "done" ONLY when you have run the real flow and seen the correct result — never when a build/test merely passes. `npm run build` passing has repeatedly hidden runtime crashes and fabrication here.
- **Browser reality:** if no interactive browser is available, INSTALL PLAYWRIGHT and run headless E2E that navigates to EVERY route, waits for mount, and asserts: no uncaught console errors, no React error-boundary/blank screen, and the key elements render. This is the only way to catch the runtime-crash class (e.g. the framer-motion import failure) that compilation misses.
- If you genuinely cannot verify a screen even with Playwright, say so explicitly in STATE_OF_TRUTH.md and answer-this.md — list exactly which screens the human must eyeball. Never claim "verified in browser" for something you could not actually render.
- Keep the adversarial harness (qa_inputs: blank / not_a_resume / sparse / strong) as a required gate; re-run it after any change to the analysis path.

## REMAINING TASKS (priority order)
P0  Resolve the framer-motion dep; bring the stack up; verify EVERY page renders (Playwright headless if needed); write STATE_OF_TRUTH.md listing what actually renders vs breaks. Run the backend suite + the adversarial harness and record REAL results.
P0  Confirm grounding/honesty behavior end-to-end INCLUDING the rendered insufficient-content panel — zero fabrication anywhere.
P1  Fix any still-broken features: admin/operator live counts + score-distribution, AI Lab career-path, REAL per-agent pipeline timings (no fake instant "5 done"), polished react-dropzone.
P1  BUILD-3 RESTRUCTURE: remove the admin/employee role split. Deliver two surfaces — (a) CONSUMER app: any user uploads their own résumé, gets grounded talent analysis; (b) OPERATOR console (single operator): usage, cost-per-analysis, LLM traces/observability, score trends, pipeline health. Repurpose Workforce Intelligence as an OPERATOR batch capability — do NOT delete it. Rip out employee accounts + fake org/multi-tenancy scaffolding.
P1  Skill-targeted learning resources tied to the résumé's real gaps (no generic resume-writing/ATS).
P2  Reconcile create_all -> Alembic as single source of truth; rename package-lock project to talentgraph-ai-frontend; fix case-sensitivity/folder-space issues so a clean clone builds on a case-sensitive filesystem.
P2  Add frontend + Playwright E2E tests covering the adversarial inputs and every route.
P2  Add an OpenAI cost guardrail for the operator/deployment.
P3  Refresh README (real screenshots, honest methodology); write Architecture doc, Testing guide, Release Notes, operator runbook. Prepare (but do NOT execute) the GitHub push + v1.0.0 tag.

## CODING STANDARDS
- Match the existing stack/conventions; don't rewrite working modules just to rewrite them. Refactor only when it clearly helps.
- Enterprise dark design system defined in build.md §2 (tokens, Inter + tabular mono, shared component kit, subtle framer-motion). Reuse it; keep it consistent.
- Every score/output carries the explainability contract (value, contributors with evidence, method, grounded rationale, provenance). LLM rationale references ONLY real contributors (keep the hallucination guard).
- No blank panels: every data view has loading (skeleton), empty (designed EmptyState), and error states.

## CONSTRAINTS
- Never fabricate data; grounded or clearly-labelled illustrative only.
- Never invent secrets; read from env; placeholders only in .env.example.
- Never git push, deploy, create accounts, spend money, delete data, or rewrite git history — document exact human steps in answer-this.md instead.
- Commit LOCALLY per phase with conventional messages (so every phase is a rollback point). Keep BUILD_LOG.md, DECISIONS.md, STATE_OF_TRUTH.md, answer-this.md current.
- DO NOT REGRESS the features Hari likes: Talent Graph (click-to-explain), Career Trajectory, Workforce Intelligence (distribution/gaps/mobility with evidence drill-down), Score Radar, Key Impact Map. Re-verify each after any change.
- Preference decisions already defaulted in answer-this.md (dark theme, teal accent, curated+labelled search course links, real-timings pipeline, consumer+operator restructure). Use them unless changed there.

## EXECUTION STRATEGY (do not stop midway)
Phase 0 — Recover the truth: inspect the repo + git state, resolve the framer-motion dep, bring the stack up, verify every route (Playwright headless if needed), run the backend suite + adversarial harness, and create STATE_OF_TRUTH.md.

**After STATE_OF_TRUTH.md is complete, DO NOT STOP.** Immediately compare the verified state against the remaining tasks and continue implementing every missing/broken item, in priority order. Keep STATE_OF_TRUTH.md updated as you discover new information. Do not ask for confirmation between phases. Continue autonomously until every acceptance criterion is satisfied or you hit a genuine blocker (per Autonomy Level) — and even then, keep working every independent thread.

## ACCEPTANCE CRITERIA
- A clean clone with only GEMINI_API_KEY or OPENAI_API_KEY set builds and runs via docker compose.
- Blank/non-résumé uploads return the honest insufficient-content state IN THE RENDERED UI — zero fabrication anywhere.
- Sparse and strong résumés return correct, grounded, evidence-backed analyses.
- Admin/operator analytics update live after a new analysis; no empty/blank panels anywhere.
- Agent pipeline shows real per-agent timings; recommendations are skill-targeted; AI confidence is defined with a tooltip (or removed).
- Consumer/operator restructure done; Workforce Intelligence preserved as an operator capability; employee/org scaffolding removed.
- All protected features still work. Every route verified (Playwright or noted for human) with a clean console.
- Nothing pushed/deployed by you; all human-only steps documented in answer-this.md.

## WHEN FINISHED, PRODUCE
- Final project summary
- Completed checklist (mapped to the acceptance criteria, each marked verified/how)
- Remaining limitations (and exactly which screens still need human eyeballing)
- Updated documentation
- Suggested git commit history (local, per phase)
- Suggested pull request description
- Release-readiness report

Start with Phase 0. The plan is your authorization — begin now without asking.
