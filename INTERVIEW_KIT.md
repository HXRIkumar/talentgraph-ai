# INTERVIEW_KIT.md — TalentGraph AI

Everything you need to talk about this project credibly. The differentiator is **honesty + explainability**, not faked scale.

---

## ⭐ Lead with this (the single best talking point)

> "The interesting engineering wasn't adding features — it was making it **honest**. An early version fabricated skills from a blank PDF; I added a **content-sufficiency gate** and **evidence-grounded extraction** so it returns an honest *'insufficient content'* state instead of inventing data."

That one sentence shows judgment, rigor, and that you understand *why* Responsible AI matters to a hiring-AI company — far more memorable than any feature list.

---

## The résumé bullet (honest version — survives "trained on what data?")

> Built **TalentGraph AI**, an explainable talent-intelligence platform — a multi-agent (LangGraph) pipeline that **grounds skill extraction in résumé evidence**, builds an embedding-based skill graph to surface adjacent skills, predicts career trajectories with an interpretable readiness model, and returns a transparent per-score "why" decomposition **with a fabrication-refusing content gate**. *FastAPI · React · sentence-transformers · PostgreSQL · Docker.*

(Do **not** inflate it to "trained on millions of career trajectories." The story is stronger *because* it's honest.)

---

## "Why Eightfold" (3 sentences, for forms / interviews)

> Eightfold's thesis — that potential is read from adjacent skills and trajectories, not keywords — is exactly the problem I wanted to build for. I built a small, honest version of it: a skill graph and trajectory engine where every recommendation is explainable and the system refuses to fabricate when it lacks evidence, which mirrors your Responsible-AI positioning. I'm drawn to working on agentic talent systems at real scale, on a stack (Python / React / SQL / Docker / Spark) I've already been building on.

---

## 60-second demo script

1. **(0:00) Frame it.** "Keyword matching misses people. TalentGraph reads the *adjacency* between skills and forecasts trajectories — and shows the why behind every number."
2. **(0:10) Talent Graph.** Open `/talent-graph`. "These teal nodes are my skills; the orange ones are skills I'm *positioned* to learn — surfaced from a real embedding similarity graph, not a keyword list." Click **Containerization** → side panel. "The score is decomposed literally: it's adjacent because I already have Docker, cosine 0.82. The model didn't guess that — it computed it."
3. **(0:25) Career Trajectory.** Open `/career`. "From my skills it infers Backend Engineer and ranks next roles by an *interpretable* readiness — Senior Backend Engineer 72%. Expand 'Why' → it's the literal weighted overlap; the gap is the missing skill (Kafka), shown as a negative contributor. The horizon is honestly labelled a heuristic."
4. **(0:40) Workforce.** Open `/workforce` → Load synthetic batch. "Same model at org scale: skill coverage, gaps, and internal-mobility candidates — and every 'ready' person drills down to *evidence*: exactly which skills they'd need."
5. **(0:52) Land it.** "Every score carries provenance and a fairness allowlist — scoring only sees skills and role history, never name or school. That's the Responsible-AI thesis, made literal."

---

## 10 likely Eightfold questions → where this project answers them

| # | Question | Where this project answers it |
|---|---|---|
| 1 | How would you build a **recommendation system** for skills/roles? | `talent/adjacency.py` + `trajectory.py` — graph-neighborhood candidate generation + interpretable scoring; `learn_probability` is an explicit weighted sum. |
| 2 | How do you represent **skills** so similar ones cluster? | `scripts/build_skill_graph.py` — MiniLM embeddings → cosine top-k **skill graph** (Docker↔Kubernetes↔Containerization emerge naturally). |
| 3 | How do you make recommendations **explainable**? | The §3.3 contract (`talent/explain.py`): every score returns `value + literal contributors + method + grounded rationale + confidence + provenance`. The `<WhyPanel/>` renders it everywhere. |
| 4 | How do you stop the LLM from **hallucinating** reasons? | `talent/llm.py` `rationale_llm()` — the LLM only *phrases*; a guard rejects/regenerates any sentence that names a skill outside the contributors, falling back to a deterministic grounded sentence. |
| 5 | How do you address **bias / fairness**? | `talent/fairness.py` — an explicit **allowlist** (skills, experience_years, role_history); emits `bias_warnings` for any proxy (name, gender, school). A governance control, tested: name/university don't change readiness. |
| 6 | How do you **orchestrate** multiple models/steps? | `agents/graph.py` — a LangGraph `StateGraph` (Resume → Skill → {Career ∥ Transparency} → Learning → Aggregator); the old deterministic agents are kept as the tools nodes call. |
| 7 | How do you do **career pathing / internal mobility**? | `trajectory.next_roles` + `workforce_service.aggregate` — readiness-ranked next roles per person, and per-target-role mobility candidates with evidence at org scale. |
| 8 | How would you **evaluate** these recommendations? | Tests assert structural correctness (readiness == sum of positive contributions; known-good neighbors; counts reconcile). I'd extend with offline ranking metrics (precision@k vs. labelled transitions) and human eval of rationales. |
| 9 | How do you handle **scale / cost**? | Embeddings are precomputed offline → the request path needs only `numpy` + a lookup; the LLM call is optional and per-headline, not per-score. |
| 10 | What's **real vs. simulated**, and why? | See the paragraph below — this is the strongest answer in the set. |

---

## "What's real vs. simulated, and why that's the responsible choice" (say this out loud)

> "Eightfold's moat is 1.6 billion real career trajectories. I don't have that, and I refuse to fake it. So I drew a hard line: everything computed is **real** — the embeddings, the cosine similarities, the skill graph, the interpretable scoring functions — and everything I *couldn't* source honestly (the skill/role ontology, the synthetic résumés, the time horizon) is **clearly labelled illustrative**, with provenance attached to every API response. That constraint made the product *better*: because the scores are explicit weighted sums, I can decompose them literally instead of asking a black box to rationalize itself. Explainability and honest provenance aren't a limitation here — they're exactly Eightfold's Responsible-AI pitch, implemented end to end."

---

## Quick technical talking points
- **Refactor, not rewrite:** the original 5-agent pipeline became LangGraph nodes that still call the original deterministic functions as tools — old `/analysis/run` keeps working and now also returns the new intelligence.
- **Interpretable by construction:** `readiness` literally equals the sum of its positive contributors (asserted in a test).
- **Light runtime:** torch is build/seed-time only; the API serves from a committed embedding cache.
- **Honest fallbacks:** no Gemini key? Scores still ship grounded deterministic rationales. No Postgres? The stateless talent endpoints still work.
