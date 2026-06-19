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

**⚠️ Build v2 input files not found on disk (agent proceeded from your prompt) — 2026-06-19:**
1. The **v2 `build.md` was never saved** — on disk `build.md` is byte-identical to `build-v1.md` (same 24752 bytes). So the detailed v2 spec (§2 design tokens, §3 QA-harness spec, §6 preference decisions) is NOT available to me. I proceeded using your *prompt* as the authoritative spec (it contains the #1 grounding fix, the 4 named QA fixtures, the IA change, the protected features, and the design direction). **Please confirm my design tokens / harness / preference choices match your §2/§6 intent**, or re-save the real v2 build.md and I'll reconcile.
2. **`answer-this.md` is the v1 template** — the "§6 defaults" your prompt says live here aren't present. I used best-judgment defaults and logged each under Non-blocking questions.
3. **`/mnt/skills/public/frontend-design/SKILL.md` does not exist** in this environment — I applied standard dark-first enterprise design judgment instead. If you have that skill, point me at it and I'll align.

None of these halted the build — the critical work (grounding/honesty, QA harness, broken-feature fixes) needs none of them.

---

## 🟡 NON-BLOCKING QUESTIONS — I implemented a default; tell me if you want it changed
*(The agent logs preference choices here. None of these stop the build.)*

*(agent: append items like "Used a timeline view for trajectories rather than a Sankey — say the word to switch.")*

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
