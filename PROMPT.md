# PROMPT — paste this into Claude Code

> Put `build.md` and `answer-this.md` in your empty project folder first, then open Claude Code in that folder and paste everything below the line.

---

You are running an unattended overnight build. I am going to sleep. Your job is to transform an existing project into **TalentGraph AI** by following the plan in `build.md`, which is in this folder. Read it fully before doing anything.

**First steps:**
1. Clone `https://github.com/HXRIkumar/Smart-Resume-Analyzer-AI-Powered-Multi-Agent-Platform.git` into *this* directory (clone its contents here; keep `build.md` and `answer-this.md` at the top level alongside it).
2. Read `build.md` end to end. Read `answer-this.md` — I have pre-answered the predictable questions there.
3. Produce `CODEBASE_MAP.md` (Phase 0) before changing any code.

**Operating rules (from `build.md` §1 — follow exactly):**
- Sort every decision into DECIDE / PARK / STOP.
  - **DECIDE:** anything with a reasonable default → pick it, log one line in `DECISIONS.md`, keep going. Never idle on these.
  - **PARK:** a real preference question that doesn't block other work → implement the most reasonable option, log it under "Non-blocking questions" in `answer-this.md`, keep going.
  - **STOP:** only things I alone can do — API keys/secrets, account creation, spending money, `git push`, deploying live, deleting data. For these: write exact instructions under "🔴 BLOCKERS" in `answer-this.md`, then **skip only that thread and continue with all independent work.** A STOP never halts the whole build.
- **Never** invent or paste real secrets. Read them from env vars; only put placeholders in `.env.example`. The app must run locally with just `GEMINI_API_KEY`.
- **Never** `git push`, deploy to a public URL, create accounts, or enable paid tiers. Commit locally after every phase with conventional messages. I'll push when I wake up.
- Work the phases in order. After each: self-verify (run tests / boot the service / hit the endpoint), fix up to 3 focused attempts per failing item, commit, and append to `BUILD_LOG.md`.
- Keep these files current the whole night: `BUILD_LOG.md`, `DECISIONS.md`, `answer-this.md`, `CODEBASE_MAP.md`.
- Maintain the **explainability contract** (`build.md` §3.3) on every score — that's the product's whole point. And keep the **honesty rule**: real computed numbers or clearly-labelled illustrative data; never present heuristics as proprietary-trained results.

**When I wake up I want to see:** a working app from a clean clone with only a Gemini key, the new talent-intelligence + workforce features wired end to end, clean per-phase commits, and `answer-this.md` listing anything you needed from me with exact instructions.

Start now with Phase 0. Don't ask me for confirmation to begin — the plan is the authorization. Go.
