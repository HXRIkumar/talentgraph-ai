"""Talent-intelligence routes: adjacency, trajectory, skill-graph, explain.

All require auth. Adjacency / trajectory / skill-graph are stateless over the
posted skill set (no DB needed) — the explainability contract travels in every
response. `/explain/{score_id}` (Phase 4) fetches a stored decomposition.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.talent import (
    AdjacencyRequest,
    GraphEdge,
    GraphNode,
    ProfileRequest,
    ProfileResponse,
    ScoreRef,
    SkillGraphRequest,
    SkillGraphResponse,
    TrajectoryRequest,
)
from app.services import talent_service
from app.talent import store
from app.talent.adjacency import AdjacentSkill, adjacent_skills
from app.talent.explain import Explainability
from app.talent.fairness import FairnessReport, check_scoring_inputs
from app.talent.trajectory import TrajectoryResult, next_roles

router = APIRouter()


@router.post(
    "/adjacency",
    response_model=list[AdjacentSkill],
    summary="Adjacent skills the person is best positioned to learn next",
)
async def post_adjacency(
    req: AdjacencyRequest, _user: User = Depends(get_current_user)
) -> list[AdjacentSkill]:
    return adjacent_skills(req.present_skills, top_n=req.top_n)


@router.post(
    "/trajectory",
    response_model=TrajectoryResult,
    summary="Current role -> ranked next roles with interpretable readiness",
)
async def post_trajectory(
    req: TrajectoryRequest, _user: User = Depends(get_current_user)
) -> TrajectoryResult:
    return next_roles(req.present_skills, recent_title=req.recent_title, top_n=req.top_n)


@router.post(
    "/skill-graph",
    response_model=SkillGraphResponse,
    summary="Color-coded skill graph (present / adjacent / missing) for visualisation",
)
async def post_skill_graph(
    req: SkillGraphRequest, _user: User = Depends(get_current_user)
) -> SkillGraphResponse:
    present, _ = store.resolve_skills(req.present_skills)
    present_set = set(present)

    adj = adjacent_skills(req.present_skills, top_n=req.top_n)
    learn_p = {a.skill: a.learn_probability for a in adj}

    # status per node
    status_map: dict[str, str] = {n: "present" for n in present}
    for a in adj:
        status_map.setdefault(a.skill, "adjacent")

    # optional: highlight a target role's missing core skills
    if req.target_role:
        role = next(
            (r for r in store.get_roles() if r["title"].lower() == req.target_role.lower()),
            None,
        )
        if role:
            for cs in role["core_skills"]:
                if cs not in present_set and cs not in status_map:
                    status_map[cs] = "missing"

    nodes = [
        GraphNode(
            id=name,
            label=name,
            status=st,
            category=store.category_of(name),
            learn_probability=learn_p.get(name),
        )
        for name, st in status_map.items()
    ]

    node_ids = set(status_map.keys())
    edges: list[GraphEdge] = []
    seen: set[tuple[str, str]] = set()
    for name in node_ids:
        for nbr, sim in store.neighbors(name):
            if nbr not in node_ids:
                continue
            key = tuple(sorted((name, nbr)))
            if key in seen:
                continue
            seen.add(key)
            edges.append(GraphEdge(
                source=key[0], target=key[1], similarity=round(sim, 4),
                edge_type=(
                    "same_category"
                    if store.category_of(key[0]) == store.category_of(key[1])
                    else "cross_category"
                ),
            ))

    return SkillGraphResponse(
        nodes=nodes,
        edges=edges,
        provenance=f"{store.skills_provenance()} | {store.graph_provenance()}",
    )


# ─── Persistent profile + explain-by-id + fairness (Phase 4) ──────────────────

@router.post(
    "/profile",
    response_model=ProfileResponse,
    summary="Build & persist a talent profile; returns fetchable score ids",
)
async def post_profile(
    req: ProfileRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    profile, traj, _adj, scores = await talent_service.build_and_store_profile(
        db,
        req.present_skills,
        owner_id=str(getattr(user, "id", "") or ""),
        resume_id=req.resume_id,
        recent_title=req.recent_title,
        top_roles=req.top_roles,
        top_adjacent=req.top_adjacent,
    )
    return ProfileResponse(
        profile_id=profile.id,
        current_role=traj.current_role,
        scores=[
            ScoreRef(
                id=s.id, kind=s.kind, label=s.label, value=round(s.value, 4),
                horizon_months=s.horizon_months,
            )
            for s in scores
        ],
        data_provenance=profile.data_provenance,
    )


@router.get(
    "/explain/{score_id}",
    response_model=Explainability,
    summary="Fetch the full §3.3 decomposition for any stored score",
)
async def get_explain(
    score_id: str,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Explainability:
    score = await talent_service.get_score(db, score_id)
    if score is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="score not found")
    return Explainability(**score.payload)


@router.get(
    "/fairness",
    response_model=FairnessReport,
    summary="Responsible-AI governance: the scoring allowlist + statement",
)
async def get_fairness(_user: User = Depends(get_current_user)) -> FairnessReport:
    # the scorers consume only 'skills' (+ role_history for trajectory)
    return check_scoring_inputs({"skills", "role_history"})
