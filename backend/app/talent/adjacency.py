"""talent/adjacency.py — Adjacent Skill Intelligence.

Given the skills a person already has, surface the skills they are best
positioned to learn next — with an explicit, documented `learn_probability`
(NOT a mystery number) and the §3.3 explainability contract naming exactly
which held skills make each candidate adjacent.

The whole thing is interpretable:
    learn_probability =
        W_SIM      * mean_similarity_to_held_skills      (how related it is)
      + W_SUPPORT  * support_factor                       (how many held skills point to it)
      + W_PREREQ   * prerequisite_factor                  (how many strong prerequisites you hold)
with the weights below. Similarities are real MiniLM cosine values from the
precomputed skill graph; nothing is trained on proprietary data.
"""

from __future__ import annotations

from collections import defaultdict

from pydantic import BaseModel

from app.talent import store
from app.talent.explain import Contributor, Explainability, decompose

# ─── Documented formula constants (interpretable, tunable) ────────────────────
W_SIM = 0.60          # weight on mean cosine similarity to held skills
W_SUPPORT = 0.25      # weight on how many held skills point to the candidate
W_PREREQ = 0.15       # weight on how many strong prerequisites are already held
SUPPORT_CAP = 4       # support saturates at 4 linking held skills
PREREQ_CAP = 3        # prerequisite credit saturates at 3
PREREQ_THRESHOLD = 0.50  # a held skill counts as a "prerequisite" above this cosine
TOP_CONTRIBUTORS = 5

METHOD = (
    "interpretable skill-graph adjacency: learn_probability = "
    f"{W_SIM}*mean_cosine_to_held + {W_SUPPORT}*support_factor + "
    f"{W_PREREQ}*prerequisite_factor (documented weighted sum, not a black box)"
)


class AdjacentSkill(BaseModel):
    skill: str
    category: str
    learn_probability: float
    support: int                      # how many held skills make it adjacent
    prerequisites: list[str]          # held skills that are strong prerequisites
    explainability: Explainability


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def adjacent_skills(
    present: list[str],
    top_n: int = 15,
    use_embedding_fallback: bool = False,
) -> list[AdjacentSkill]:
    """Rank skills the person does NOT yet have but is well-positioned to learn.

    Args:
        present: raw skill strings (résumé skills). Resolved to canonical names.
        top_n: number of adjacent skills to return.
        use_embedding_fallback: if True, try to embedding-match unmatched raw
            skills (needs torch); off by default to stay light/deterministic.

    Returns:
        Ranked list of AdjacentSkill, each with the full explainability contract.
    """
    held, unmatched = store.resolve_skills(present)
    if use_embedding_fallback and unmatched:
        for raw in unmatched:
            c = store.resolve_skill_by_embedding(raw)
            if c and c not in held:
                held.append(c)
    held_set = set(held)

    # Gather candidate links: candidate -> [(held_skill, similarity), ...]
    links: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for h in held:
        for nbr, sim in store.neighbors(h):
            if nbr in held_set:
                continue
            links[nbr].append((h, sim))

    provenance = (
        f"{store.skills_provenance()} | graph: top-k MiniLM cosine "
        f"({store.graph_meta().get('model')})"
    )

    results: list[AdjacentSkill] = []
    for candidate, pairs in links.items():
        pairs.sort(key=lambda p: p[1], reverse=True)
        sims = [s for _, s in pairs]
        support = len(pairs)
        mean_sim = sum(sims) / support
        prereqs = [h for h, s in pairs if s >= PREREQ_THRESHOLD]

        support_factor = min(support, SUPPORT_CAP) / SUPPORT_CAP
        prereq_factor = min(len(prereqs), PREREQ_CAP) / PREREQ_CAP
        learn_p = _clamp01(
            W_SIM * mean_sim + W_SUPPORT * support_factor + W_PREREQ * prereq_factor
        )

        contributors = [
            Contributor(
                factor=h,
                direction="positive",
                weight=round(s, 4),
                evidence=f"related skill you already have (cosine {s:.2f})",
            )
            for h, s in pairs[:TOP_CONTRIBUTORS]
        ]

        explain = decompose(
            value=learn_p,
            label=f"Learnability of {candidate}",
            contributors=contributors,
            method=METHOD,
            data_provenance=provenance,
        )
        results.append(
            AdjacentSkill(
                skill=candidate,
                category=store.category_of(candidate),
                learn_probability=round(learn_p, 4),
                support=support,
                prerequisites=prereqs,
                explainability=explain,
            )
        )

    results.sort(key=lambda r: (r.learn_probability, r.support), reverse=True)
    return results[:top_n]
