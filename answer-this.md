# answer-this.md

This file is the channel between you (Hari) and the overnight agent. The agent writes here; you read it when you wake up. It has three sections. The agent keeps them current.

I've **pre-answered** the predictable questions so the agent doesn't stall. The only thing I expect to actually block is the Gemini API key.

---

## 🔴 BLOCKERS — agent needs you before these specific threads can finish
*(The agent fills this in. Each item = exact steps for you to run. Everything not listed here was buildable without you.)*

**Pre-known blocker — Gemini API key (do this first when you wake up):**
1. Go to https://aistudio.google.com → "Get API key" (free tier is fine).
2. Put it in `.env` as `GEMINI_API_KEY=...`.
3. Restart: `docker compose up --build` (or `make dev`).
> The agent should have built everything so the app runs *locally* on just this key, and mocked Gemini under a `TESTING` flag so tests pass without it.

*(agent: add any new blockers below this line)*

**🔧 RECOVERY SESSION (2026-06-28) — status + what needs you:**
- ✅ Verified by RUNNING it (Playwright headless, real browser): all 8 routes render, no framer-motion crash, grounding works in-browser (blank → honest insufficient panel, zero fabrication). 57 backend tests + live adversarial harness pass.
- ✅ Fixed & browser-verified: **admin analytics** (live KPIs + score distribution) and **AI Lab** (real per-agent timings + real decision metrics, no more fake animation/hardcoded numbers).
- ✅ **build-3 DONE** — Operator Console with real observability (LLM/cost/pipeline health); consumer = any user; no org/multi-tenancy existed to remove. Verified in browser.
- ✅ **create_all→Alembic reconciled** — fixed the fresh-DB migration crash; compose migrates then serves; verified all 9 tables on a clean DB. "Clean clone builds+runs" now holds via migrations.
- ✅ skill-targeted learning is gap-based (recs derive from real missing role skills, per-skill, labelled illustrative).
- 🟡 **Human-only when ready:** `git push` the recovery commits to `origin` (github.com/HXRIkumar/talentgraph-ai) and tag `v1.0.0`; optional deploy per DEPLOY.md. I never push/deploy/create accounts/spend money.
- ⏳ **Optional future enhancements (not blocking):** enforce a hard OpenAI spend cap (currently observability + estimate only); instrument per-agent timings for the new talent nodes (show "–" today, honest); react-dropzone visual polish. See STATE_OF_TRUTH.md.

**⚠️ Build v2 input files not found on disk (agent proceeded from your prompt) — 2026-06-19:**
1. The **v2 `build.md` was never saved** — on disk `build.md` is byte-identical to `build-v1.md` (same 24752 bytes). So the detailed v2 spec (§2 design tokens, §3 QA-harness spec, §6 preference decisions) is NOT available to me. I proceeded using your *prompt* as the authoritative spec (it contains the #1 grounding fix, the 4 named QA fixtures, the IA change, the protected features, and the design direction). **Please confirm my design tokens / harness / preference choices match your §2/§6 intent**, or re-save the real v2 build.md and I'll reconcile.
2. **`answer-this.md` is the v1 template** — the "§6 defaults" your prompt says live here aren't present. I used best-judgment defaults and logged each under Non-blocking questions.
3. **`/mnt/skills/public/frontend-design/SKILL.md` does not exist** in this environment — I applied standard dark-first enterprise design judgment instead. If you have that skill, point me at it and I'll align.

None of these halted the build — the critical work (grounding/honesty, QA harness, broken-feature fixes) needs none of them.

---

## 🟡 NON-BLOCKING QUESTIONS — I implemented a default; tell me if you want it changed
*(The agent logs preference choices here. None of these stop the build.)*

*(agent: append items like "Used a timeline view for trajectories rather than a Sankey — say the word to switch.")*

**v2 choices (say the word to change):**
- **Design pass scoped to verifiable changes.** I added enterprise polish I could verify headlessly (tabular numbers app-wide, framer-motion page transitions, focus rings, reduced-motion, an EmptyState component kit, honest loading/empty/error states) and kept the talent-intelligence-led IA with ATS demoted to a secondary "Résumé health" section. I deliberately did NOT do a sweeping redesign of the protected features' internals — there's no headless browser here to catch a v1-style runtime regression, and you said don't regress them. **If you want the fuller visual overhaul / a dedicated "Résumé Health" route, say so and I'll do it now that the stack runs and you can eyeball it.**
- **The 4 §6 preference decisions** weren't on disk (no v2 build.md/answer-this) — I used sensible defaults throughout (logged in DECISIONS.md). Tell me the actual §6 choices and I'll reconcile.
- **Grounding thresholds** (insufficient if <15 words or 0 résumé signals; ambiguous-skill filter) are documented heuristics — tunable in `backend/app/talent/grounding.py` if you want them stricter/looser.

**⚠️ One verification I could NOT do here:** a literal pixel-level click-through of the rendered UI (no headless browser in this environment). I verified the full data path the UI consumes — the live HTTP API end-to-end on all 4 fixtures + every protected endpoint — plus `npm run build`, eslint `no-undef` (the v1 crash class), and the dev server serving "TalentGraph AI". **The stack is left running** — open **http://localhost:5173** to eyeball it (login: register a user, or `docker compose exec backend python scripts/seed_data.py` for admin@talentgraph.ai / Admin123!). To restart: `docker compose up -d`.

---

## ⚙️ PRE-ANSWERED DEFAULTS (so you don't get asked)

- **Product name:** TalentGraph AI. Don't rename the GitHub repo (that's a manual step for me).
- **Runtime LLM:** default to **Gemini** (free, already wired). Make the provider a config switch so I can add Anthropic later. Note: my "Claude Max" is for running *you* (Claude Code), not for the app's runtime calls — don't depend on it at runtime.
- **Embeddings:** local `all-MiniLM-L6-v2` via sentence-transformers. CPU is fine. No paid embedding API.
- **Skill/role data:** prefer real public sources (ESCO / O*NET) if reachable; otherwise LLM-curate and clearly label provenance as illustrative. Honesty over impressiveness.
- **Database:** keep PostgreSQL. Add new tables via a NEW Alembic migration; never edit old migrations; keep old flows working.
- **Sample data:** generate ~15–25 synthetic résumés for the workforce demo. Label them synthetic.
- **Don't deploy.** Write `DEPLOY.md` with Render + Vercel steps for me instead. I'll create accounts and click deploy myself.
- **Don't push to GitHub.** Commit locally per phase; I'll review and push.
- **Auth/OAuth:** Google OAuth stays optional. Don't block the build on it; plain JWT login is enough for the demo.
- **If a dependency version conflicts:** pick the nearest working pin, log it in `DECISIONS.md`, and note it under Non-blocking questions.
- **Scope priority if you run low on time:** Adjacent Skill Intelligence → Career Trajectory → Explainability → Workforce dashboard → LangGraph polish. Ship the first three fully before anything stretch.

---

## 🟢 STUCK (technical, you tried 3x) — log here and move on
*(agent: anything you couldn't resolve after a few attempts, with what you tried, so I can unblock fast.)*
