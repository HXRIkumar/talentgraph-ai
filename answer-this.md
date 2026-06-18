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

**Agent summary (2026-06-19): only the items below need you. The whole app was built to run without any of them.**

1. **Gemini API key** (above) — OPTIONAL. The app runs fully without it: every score gets a grounded, deterministic rationale. Add the key only if you want the LLM to *phrase* rationales (still guarded against hallucination). Tests run with `TESTING=1` (mocked, no key).
2. **`git push`** — I committed locally only (13 clean per-phase commits). Review with `git log --oneline` and push when ready. 🔴 you.
3. **Deploy** (Render + Vercel) — I wrote exact steps in `DEPLOY.md`. Account creation / key entry / clicking Deploy are 🔴 you.
4. **Docker daemon was DOWN in my build environment** — so I could NOT run `docker compose up --build` here. I verified locally instead (python3.11 venv + `pytest` 47/47 green; frontend `npm run build` green). The compose files are intact and correct; please run `docker compose up --build` on your machine to confirm the full stack boots (expected to work; the first build is slow due to torch). This is the one thing I couldn't self-verify end-to-end.

---

## 🟡 NON-BLOCKING QUESTIONS — I implemented a default; tell me if you want it changed
*(The agent logs preference choices here. None of these stop the build.)*

*(agent: append items like "Used a timeline view for trajectories rather than a Sankey — say the word to switch.")*

**Choices I made (say the word to change any):**
- **Skill-graph layout:** deterministic concentric layout (present in centre, adjacent around) instead of `d3-force`/`elkjs` — zero extra deps, deterministic, clearer for a small status-grouped graph. build.md allowed either.
- **Graph library:** `reactflow` v11 (the React-18-compatible classic package build.md named), not the v12 `@xyflow/react`.
- **Ontology provenance:** LLM-curated *illustrative* 712 skills / 82 roles (not a live ESCO/O*NET scrape — too slow/risky overnight; the labelled-illustrative fallback is what build.md sanctioned). Honesty preserved via provenance on every response.
- **LLM rationale is opt-in:** every score ships a grounded *deterministic* rationale by default (no N× LLM calls per request). `rationale_llm()` (guarded) is wired and ready — say the word to make scores call the LLM live.
- **Repo layout:** flattened the cloned `smart-resume-analyzer/` to the repo root (so build.md's paths resolve); kept the original fancy GitHub README as `README_LEGACY.md`.
- **Trajectory:** excludes junior/entry roles from "next role" suggestions (unless you're currently junior). Tweak the markers in `trajectory.py` if you disagree.
- **Data model:** collapsed §3.4's separate ROLE_READINESS + ADJACENT_SKILLS into one `talent_scores` ledger (kind discriminator) — simpler and exactly what `/explain/{id}` needs. SKILLS/SKILL_EDGES tables exist for schema fidelity but the runtime reads the JSON graph (faster).
- **Committed the generated embeddings/graph** (~1 MB .npy + JSON) so a clean clone + tests work without installing torch. `make graph` regenerates.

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

**Nothing is stuck.** All 11 phases (0–10) completed with clean per-phase commits; backend suite 47/47 green; frontend `npm run build` green.

The only thing I could not self-verify (because the Docker daemon was down in my environment, not a code problem) is a full `docker compose up --build` boot of the whole stack — see BLOCKER #4. Everything was verified locally instead (venv + pytest + uvicorn-level import + vite build). Visual confirmation of the new React pages in a browser is also yours to eyeball (I can't run a browser headless).
