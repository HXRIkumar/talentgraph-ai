"""talent/trajectory.py — Career Trajectory engine.

Current role(s) -> ranked next roles, each with an interpretable **readiness**
score, a horizon, and the §3.3 explainability contract.

Readiness is a literal weighted overlap of the person's skills against a role's
`core_skills`, where each core skill is worth an equal share `1/len(core)`:
  - held skill            -> full credit  (+share)
  - missing-but-adjacent  -> partial credit (ADJACENT_CREDIT * share)  [graph-adjacent to a held skill]
  - missing entirely      -> no credit, shown as a negative gap (-share)
So readiness == sum of positive contributions, and the negative contributors
show exactly what's missing. The horizon is an explicitly-labelled heuristic.
Nothing is trained on proprietary data.
"""

from __future__ import annotations

from pydantic import BaseModel

from app.talent import store
from app.talent.explain import Contributor, Explainability, decompose

ADJACENT_CREDIT = 0.40        # discount applied to missing-but-learnable core skills
READINESS_FLOOR = 0.45        # a role must clear this to be suggested as "next"
TITLE_WEIGHT = 0.5            # blend of title-match vs readiness when inferring current role

READINESS_METHOD = (
    "interpretable weighted skill-overlap vs role core skills: each core skill = "
    f"1/N share; held=full credit, adjacent(learnable)={ADJACENT_CREDIT}x credit, "
    "missing=gap. (transparent weighted sum, not a black box)"
)
HORIZON_METHOD = (
    "HEURISTIC time-to-readiness bucket (6/12/18/24 months) from readiness + the "
    "number of missing core skills — illustrative, NOT a statistical forecast"
)


# ─── models ───────────────────────────────────────────────────────────────────

class RoleReadiness(BaseModel):
    role: str
    family: str
    readiness: float
    horizon_months: int
    present_core: list[str]
    adjacent_core: list[str]       # missing but learnable (graph-adjacent)
    missing_core: list[str]        # missing and not adjacent
    explainability: Explainability


class TrajectoryResult(BaseModel):
    current_role: str
    current_readiness: RoleReadiness
    next_roles: list[RoleReadiness]


# ─── helpers ──────────────────────────────────────────────────────────────────

def _adjacency_map(held: list[str]) -> dict[str, float]:
    """skill -> best cosine similarity to any held skill (excludes held)."""
    held_set = set(held)
    adj: dict[str, float] = {}
    for h in held:
        for nbr, sim in store.neighbors(h):
            if nbr in held_set:
                continue
            if sim > adj.get(nbr, 0.0):
                adj[nbr] = sim
    return adj


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def horizon_months(readiness: float, missing_count: int) -> int:
    """Documented heuristic — labelled as such in the explainability `method`."""
    if readiness >= 0.85:
        base = 6
    elif readiness >= 0.70:
        base = 12
    elif readiness >= 0.50:
        base = 18
    else:
        base = 24
    if missing_count >= 4 and base < 24:
        base += 6
    return min(base, 24)


def role_readiness(held: list[str], role: dict, adj: dict[str, float] | None = None) -> RoleReadiness:
    """Interpretable readiness of a held skill set for a role."""
    if adj is None:
        adj = _adjacency_map(held)
    held_set = set(held)
    core = role["core_skills"]
    n = max(len(core), 1)
    share = 1.0 / n

    present_core, adjacent_core, missing_core = [], [], []
    contributors: list[Contributor] = []
    total = 0.0

    for cs in core:
        if cs in held_set:
            total += share
            present_core.append(cs)
            contributors.append(Contributor(
                factor=cs, direction="positive", weight=round(share, 4),
                evidence="present in profile",
            ))
        elif cs in adj:
            credit = ADJACENT_CREDIT * share
            total += credit
            adjacent_core.append(cs)
            contributors.append(Contributor(
                factor=cs, direction="positive", weight=round(credit, 4),
                evidence=f"missing but adjacent/learnable (cosine {adj[cs]:.2f})",
            ))
        else:
            missing_core.append(cs)
            contributors.append(Contributor(
                factor=cs, direction="negative", weight=round(-share, 4),
                evidence="not found in profile",
            ))

    readiness = _clamp01(total)
    horizon = horizon_months(readiness, len(missing_core))
    provenance = f"{store.roles_provenance()} | {store.skills_provenance()}"
    explain = decompose(
        value=readiness,
        label=f"{role['title']} readiness",
        contributors=contributors,
        method=READINESS_METHOD + " | horizon: " + HORIZON_METHOD,
        data_provenance=provenance,
    )
    return RoleReadiness(
        role=role["title"],
        family=role.get("family", ""),
        readiness=round(readiness, 4),
        horizon_months=horizon,
        present_core=present_core,
        adjacent_core=adjacent_core,
        missing_core=missing_core,
        explainability=explain,
    )


_JUNIOR_MARKERS = ("junior", "intern", "graduate", "trainee", "associate", "entry")


def _is_junior(title: str) -> bool:
    t = title.lower()
    return any(m in t for m in _JUNIOR_MARKERS)


def _title_similarity(recent_title: str, role_title: str) -> float:
    a = set(recent_title.lower().split())
    b = set(role_title.lower().split())
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


NO_SKILLS_METHOD = "no skills provided — nothing to score"
NO_FIT_METHOD = (
    "every role in the catalogue scored 0 readiness — not one core skill of any "
    "role is held or adjacent to a held skill, so there is no best fit to report"
)


def _empty_role(method: str = NO_SKILLS_METHOD) -> RoleReadiness:
    """Honest zero-state when there is no role to report (grounding).

    Two ways to reach it, and the caller says which: no skills were supplied, or
    skills were supplied and scored zero against every role.
    """
    return RoleReadiness(
        role="", family="", readiness=0.0, horizon_months=0,
        present_core=[], adjacent_core=[], missing_core=[],
        explainability=decompose(
            value=0.0, label="No role inferred",
            contributors=[], method=method,
            data_provenance=store.roles_provenance(),
        ),
    )


def infer_current_role(held: list[str], recent_title: str | None = None) -> RoleReadiness:
    """Best-fit current role. If a recent title is given, blend a title match with
    readiness; otherwise pick the highest-readiness role. Documented heuristic."""
    if not [h for h in (held or []) if h]:
        return _empty_role()
    roles = store.get_roles()
    adj = _adjacency_map(held)
    scored = []
    for role in roles:
        rr = role_readiness(held, role, adj)
        if recent_title:
            blend = TITLE_WEIGHT * _title_similarity(recent_title, role["title"]) \
                + (1 - TITLE_WEIGHT) * rr.readiness
        else:
            blend = rr.readiness
        scored.append((blend, rr))

    # A role with 0.0 readiness is not a fit and must never be named as one.
    # readiness is 0.0 exactly when neither `present_core` nor `adjacent_core`
    # holds a single entry — nothing about this person matched that role at all.
    # Ranking those alongside the rest hands the answer to whatever breaks the
    # tie: a title string the user typed, or, when every score is 0.0, the
    # catalogue's array order. A baker's skills used to come back as "Backend
    # Engineer, 0% match" purely because Backend Engineer is the first object in
    # roles.json.
    fits = [s for s in scored if s[1].readiness > 0.0]
    if not fits:
        return _empty_role(NO_FIT_METHOD)
    fits.sort(key=lambda x: x[0], reverse=True)
    return fits[0][1]


def next_roles(held: list[str], recent_title: str | None = None, top_n: int = 5) -> TrajectoryResult:
    """Rank plausible next roles by readiness.

    Candidate set = the current role's `typical_next_roles` (career-path signal)
    UNION any role clearing the readiness floor — then ranked by readiness.
    """
    held = [h for h in (held or []) if h]
    if not held:  # no skills -> no trajectory (honesty gate)
        return TrajectoryResult(current_role="", current_readiness=_empty_role(), next_roles=[])

    roles_by_title = {r["title"]: r for r in store.get_roles()}
    adj = _adjacency_map(held)

    current = infer_current_role(held, recent_title)
    current_role_def = roles_by_title.get(current.role, {})
    typical_next = set(current_role_def.get("typical_next_roles", []))
    # don't recommend stepping backwards into the current role's prior roles
    prior_roles = set(current_role_def.get("typical_prior_roles", []))
    current_is_junior = _is_junior(current.role)

    candidates: dict[str, RoleReadiness] = {}
    for title, role in roles_by_title.items():
        if title == current.role or title in prior_roles:
            continue
        # don't recommend a junior/entry role unless the person is currently junior
        if _is_junior(title) and not current_is_junior and title not in typical_next:
            continue
        rr = role_readiness(held, role, adj)
        if rr.readiness >= READINESS_FLOOR or title in typical_next:
            candidates[title] = rr

    # rank by readiness (dominant); "typical next" is only a tiebreaker so the
    # ordering stays strictly by readiness as the acceptance criteria require.
    ranked = sorted(
        candidates.values(),
        key=lambda r: (round(r.readiness, 3), r.role in typical_next),
        reverse=True,
    )
    return TrajectoryResult(
        current_role=current.role,
        current_readiness=current,
        next_roles=ranked[:top_n],
    )
