# DECISIONS.md — TalentGraph AI

## Recovery session (2026) — verify-by-running
- [rec] Verification via Playwright headless (all routes) + real-browser upload flows + backend suite + adversarial harness. No feature marked done without seeing it render.
- [rec] **Admin → Operator Console** (build-3): reframed the single admin role as the operator surface rather than a risky role-enum/DB migration. No employee/org/tenant scaffolding existed (role model is `user|admin`) so there was nothing structural to remove. Kept `role="admin"` internally = operator. Added real operator observability (`/admin/operator-metrics`): LLM config, cost estimate (labelled; $0 mocked), pipeline health from the real audit log. Workforce preserved.
- [rec] **Alembic = single schema source.** Fixed migration 001 (removed 3 duplicate `create_index` calls that crashed `alembic upgrade head` on a fresh DB — the columns already had `index=True`; create_all had masked it). Editing this old migration is safe: it had never applied cleanly (create_all built the tables, alembic was stamped). Compose now runs `alembic upgrade head` then uvicorn; removed `create_all` from the app lifespan. Verified: fresh DB → all 9 tables; running stack healthy after recreate.
- [rec] Admin analytics bug was a frontend/backend field-name contract mismatch (not a query bug); fixed in the frontend. AI Lab fabrication (fake setInterval + hardcoded metrics) replaced with real `agent_pipeline_log` timings + real `component_scores`.

---

# DECISIONS.md — TalentGraph AI (Build v2)

Defaults chosen during the v2 (QA-driven correctness + design) pass. One line each.
v1 decisions were archived in `DECISIONS-v1.md`, which was removed in the
rename cleanup along with the other `*-v1.md` files and `README_LEGACY.md`.
They remain in git history.

## v2 transition
- [v2] The v2 `build.md` / `answer-this.md` §6 weren't on disk (build.md == build-v1.md; answer-this reset to template). Proceeded using the **prompt** as the authoritative spec; logged the gap in `answer-this.md` BLOCKERS. Committed the user's archive files (`*-v1.md`; since removed — see git history).
- [v2] Phase order: did **Phase 0 (harness) → Phase 2 (grounding) → Phase 1 (design)** rather than 0→1→2, because the prompt makes grounding the #1 non-negotiable that "comes before any visual work."

## v2 Phase 0 — QA harness + housekeeping
- [0] Adversarial harness = 4 generated PDFs (blank/not_a_resume/sparse_resume/strong_resume) run through the REAL analyze graph (`scripts/qa_audit.py` for manual audit, `tests/test_grounding.py` for assertions). Fixtures generated at runtime (PDFs are git-ignored).
- [0] Housekeeping: synced `package-lock.json` package name to `talentgraph-ai-frontend`; removed unused imports (`Legend`, `api`).

## v2 Phase 2 — grounding & honesty (the critical fix)
- [2] **Content-sufficiency gate** (`talent/grounding.py`): a parse is "insufficient_content" if `< 15` words OR zero résumé signals (no section header at line-start, email, 4-digit year, or phone). Insufficient → honest empty state: zero skills, zero scores, no trajectory/adjacency/learning, a clear message. Documented heuristic.
- [2] **False-positive skill cleaning** (`clean_skills`): drop ambiguous short/common-word skills (`C, R, Go, D, less, excel, gin, lean, apache`) when no distinctive skill corroborates them; drop standalone `Apache` when `Apache <X>` is present. Added `SQL`/`NoSQL` to the matcher (were missing).
- [2] **Empty-skill guards**: `trajectory.next_roles([])` / `infer_current_role([])` return an honest empty role (no fabricated "typical next" roles); `adjacent_skills([])` already returns `[]`.
- [2] `content_status` + `content_message` ride in the `career_predictions` bundle (no schema change) so the frontend can render the honest insufficient-content state.
- [2] Section-header detection matches line-start headers incl. inline labels ("Skills: Python, …") so terse/inline résumés aren't wrongly flagged insufficient, while prose (a recipe) stays insufficient.
- [2] Frontend honesty: Dashboard uses REAL `component_scores` / `keyword_heatmap` / illustrative `learning`; removed random proficiency, arithmetic breakdown, hardcoded courses; added insufficient-content panel.
- [2] **Ran the full stack via Docker** (daemon was up this time) and verified grounding end-to-end over HTTP (`scripts/qa_e2e.py`) — not just the in-process harness. Postgres remapped to 5434 / redis 6381 (from earlier) avoided clashes.

## v2 — publishing prep
- [pub] **Secret scan passed**: exact `.env` never committed in any commit; only `.env.example` placeholders in history; the real OpenAI key fragment appears 0× across all history. Safe to publish.
- [pub] **Untracked the binary embedding cache** (`*.npy`, gitignored) per the publish brief — reverses the v1 "commit the .npy" choice. The committed `skill_graph.json` + `skills_index.json` keep the app/tests working torch-free; `make seed` / `build_skill_graph.py` regenerate the `.npy`. Verified the test suite (57) still passes without the tracked `.npy`.
- [pub] Renamed "Smart Resume Analyzer" → "TalentGraph AI" in all **code/config** (Dockerfile, Makefile, docker-compose×2, .env.example, main.py, exceptions.py, ci.yml, setup.sh, Sidebar). **Kept** honest provenance references in `build.md`/`PROMPT.md`/`CODEBASE_MAP.md` (they accurately describe transforming the upstream repo). Left the internal DB name `smart_resume` (functional identifier, not the flagged brand string, and the running volume uses it).
- [pub] Rewrote `README.md` leading with the anti-fabrication grounding story; updated INTERVIEW_KIT with the v2 résumé bullet + "lead with honesty" talking point + why-Eightfold.

## v2 Phase 1 — design polish + IA
- [1] `framer-motion` for page transitions (build.md design direction); pinned `framer-motion@11.3.8`.
- [1] Tabular numbers applied globally via a `.font-mono` CSS rule (one change → every score aligns) rather than per-component classes.
- [1] **Scoped the design pass to verifiable, low-regression changes** (tokens, motion, EmptyState kit) instead of a sweeping redesign — no headless browser here to catch a v1-style runtime regression, and the protected features (Talent Graph/Career/Workforce/Radar/Impact Map) must not regress. Deeper visual overhaul deferred to when the human can verify visually. PARKed in answer-this.md.