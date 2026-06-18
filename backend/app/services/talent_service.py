"""talent_service — persist computed talent profiles + their explainable scores.

The stateless `/talent/adjacency` & `/talent/trajectory` endpoints don't touch
the DB. This service is for the PERSISTENT flow: build a profile, store it plus
every score's full §3.3 payload as `TalentScore` rows, so any score can later be
fetched by id via `/talent/explain/{score_id}`. Reused by the workforce batch.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.talent import TalentProfile, TalentScore
from app.talent import store
from app.talent.adjacency import AdjacentSkill, adjacent_skills
from app.talent.trajectory import TrajectoryResult, next_roles


async def build_and_store_profile(
    db: AsyncSession,
    skills: list[str],
    *,
    owner_id: Optional[str] = None,
    resume_id: Optional[str] = None,
    recent_title: Optional[str] = None,
    experience: Optional[dict] = None,
    education: Optional[dict] = None,
    top_roles: int = 5,
    top_adjacent: int = 15,
) -> tuple[TalentProfile, TrajectoryResult, list[AdjacentSkill], list[TalentScore]]:
    """Compute trajectory + adjacency for a skill set, persist the profile and
    one TalentScore row per emitted score. Returns everything; caller commits."""
    traj = next_roles(skills, recent_title=recent_title, top_n=top_roles)
    adj = adjacent_skills(skills, top_n=top_adjacent)

    provenance = f"{store.skills_provenance()} | {store.roles_provenance()}"
    profile = TalentProfile(
        owner_id=str(owner_id) if owner_id else None,
        resume_id=str(resume_id) if resume_id else None,
        skills=list(skills),
        experience=experience or {},
        education=education or {},
        explainability={
            "current_role": traj.current_readiness.explainability.model_dump(),
        },
        data_provenance=provenance,
    )
    db.add(profile)
    await db.flush()  # assign profile.id

    scores: list[TalentScore] = []
    for rr in [traj.current_readiness, *traj.next_roles]:
        ts = TalentScore(
            profile_id=profile.id,
            kind="role_readiness",
            label=rr.explainability.label,
            value=rr.readiness,
            horizon_months=rr.horizon_months,
            payload=rr.explainability.model_dump(),
        )
        db.add(ts)
        scores.append(ts)

    for a in adj:
        ts = TalentScore(
            profile_id=profile.id,
            kind="adjacency",
            label=a.explainability.label,
            value=a.learn_probability,
            payload=a.explainability.model_dump(),
        )
        db.add(ts)
        scores.append(ts)

    await db.flush()
    return profile, traj, adj, scores


async def get_score(db: AsyncSession, score_id: str) -> Optional[TalentScore]:
    res = await db.execute(select(TalentScore).where(TalentScore.id == score_id))
    return res.scalar_one_or_none()


async def get_profile(db: AsyncSession, profile_id: str) -> Optional[TalentProfile]:
    res = await db.execute(select(TalentProfile).where(TalentProfile.id == profile_id))
    return res.scalar_one_or_none()
